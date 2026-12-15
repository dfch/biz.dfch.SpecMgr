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

"""Tests for the generic ``set_status`` ``@mcp.tool()`` wrapper (feat-22-consolidate-mutation-tools, Phase 4).

Parameterized over all document types (ACC-004); seeds a real, persisted
document per type via the domain's own ``create_<d>`` tool in a temp
``SPECMGR_DOCS_DIR`` (mirroring the fixture strategy of
``tests/general/tools/test_update.py``) -- and covers: status changed +
``updated`` bumped (microsecond timestamp) + body untouched (whole-body
domains: raw body byte-identical); each domain's closed-vocabulary
enforcement (positive value from the domain's own ``_ALLOWED_STATUSES``;
negative value valid in one domain but invalid in the tested one -- each a
non-raising, structured ``InvalidStatusResult`` (DEC
b399f1ce-ed42-4929-b01c-7a57d18e8014) with the file left byte-identical on
disk, its ``message`` wording pinned by a dedicated regression test); and
the per-domain not-found errors for an unknown id.

The per-type case data ties each ``valid_status``/``invalid_status`` pair
to the domain's own closed set (the authoritative source of truth in
``models/<v>/frontmatter.py`` -- imported as a private name here on
purpose) -- the case-data test asserts the membership relations rather
than trusting the pair literals.
"""

from __future__ import annotations

import importlib
import re
import tempfile
import textwrap
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from unittest import mock

import frontmatter

from biz.dfch.specmgr.dec.models.v1 import DecDocument, DecFrontmatter
from biz.dfch.specmgr.dec.models.v1.frontmatter import _ALLOWED_STATUSES as _DEC_ALLOWED_STATUSES
from biz.dfch.specmgr.dec.tools._paths import DecNotFoundError, dec_base_dir
from biz.dfch.specmgr.dec.tools.create_dec import create_dec
from biz.dfch.specmgr.dec.tools.list_dec import list_dec
from biz.dfch.specmgr.feat.models.v1 import FeatFrontmatter
from biz.dfch.specmgr.feat.models.v1.frontmatter import _ALLOWED_STATUSES as _FEAT_ALLOWED_STATUSES
from biz.dfch.specmgr.feat.tools._paths import FEAT_DIR_ENV_VAR, FeatNotFoundError, feat_base_dir
from biz.dfch.specmgr.feat.tools.create_feat import create_feat
from biz.dfch.specmgr.feat.tools.list_feat import list_feat
from biz.dfch.specmgr.general.models import InvalidStatusResult, ParseFailureResult
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._splice import body_text
from biz.dfch.specmgr.general.tools.set_status import set_status
from biz.dfch.specmgr.gol.models.v1 import GolDocument, GolFrontmatter
from biz.dfch.specmgr.gol.models.v1.frontmatter import _ALLOWED_STATUSES as _GOL_ALLOWED_STATUSES
from biz.dfch.specmgr.gol.tools._paths import GolNotFoundError, gol_base_dir
from biz.dfch.specmgr.gol.tools.create_gol import create_gol
from biz.dfch.specmgr.gol.tools.list_gol import list_gol
from biz.dfch.specmgr.prb.models.v1 import PrbDocument, PrbFrontmatter
from biz.dfch.specmgr.prb.models.v1.frontmatter import _ALLOWED_STATUSES as _PRB_ALLOWED_STATUSES
from biz.dfch.specmgr.prb.tools._paths import PrbNotFoundError, prb_base_dir
from biz.dfch.specmgr.prb.tools.create_prb import create_prb
from biz.dfch.specmgr.prb.tools.list_prb import list_prb
from biz.dfch.specmgr.qa.models.v2 import QaDocument, QaFrontmatter
from biz.dfch.specmgr.qa.models.v2.frontmatter import _ALLOWED_STATUSES as _QA_ALLOWED_STATUSES
from biz.dfch.specmgr.qa.tools._paths import QaNotFoundError, qa_base_dir
from biz.dfch.specmgr.qa.tools.create_qa import create_qa
from biz.dfch.specmgr.qa.tools.list_qa import list_qa
from biz.dfch.specmgr.req.models.v1 import ReqDocument, ReqFrontmatter
from biz.dfch.specmgr.req.models.v1.frontmatter import _ALLOWED_STATUSES as _REQ_ALLOWED_STATUSES
from biz.dfch.specmgr.req.tools._paths import ReqNotFoundError, req_base_dir
from biz.dfch.specmgr.req.tools.create_req import create_req
from biz.dfch.specmgr.req.tools.list_req import list_req
from biz.dfch.specmgr.rsk.models.v1 import RskDocument, RskFrontmatter
from biz.dfch.specmgr.rsk.models.v1.frontmatter import _ALLOWED_STATUSES as _RSK_ALLOWED_STATUSES
from biz.dfch.specmgr.rsk.tools._paths import RskNotFoundError, rsk_base_dir
from biz.dfch.specmgr.rsk.tools.create_rsk import create_rsk
from biz.dfch.specmgr.rsk.tools.list_rsk import list_rsk
from biz.dfch.specmgr.sop.models.v1 import SopDocument, SopFrontmatter
from biz.dfch.specmgr.sop.models.v1.frontmatter import _ALLOWED_STATUSES as _SOP_ALLOWED_STATUSES
from biz.dfch.specmgr.sop.tools._paths import SopNotFoundError, sop_base_dir
from biz.dfch.specmgr.sop.tools.create_sop import create_sop
from biz.dfch.specmgr.sop.tools.list_sop import list_sop
from biz.dfch.specmgr.sysrs.models.v1 import SysrsDocument, SysrsFrontmatter
from biz.dfch.specmgr.sysrs.models.v1.frontmatter import _ALLOWED_STATUSES as _SYSRS_ALLOWED_STATUSES
from biz.dfch.specmgr.sysrs.tools._paths import SysrsNotFoundError, sysrs_base_dir
from biz.dfch.specmgr.sysrs.tools.create_sysrs import create_sysrs
from biz.dfch.specmgr.sysrs.tools.list_sysrs import list_sysrs
from biz.dfch.specmgr.tsk.models.v1 import TskDocument, TskFrontmatter
from biz.dfch.specmgr.tsk.models.v1.frontmatter import _ALLOWED_STATUSES as _TSK_ALLOWED_STATUSES
from biz.dfch.specmgr.tsk.tools._paths import TskNotFoundError, tsk_base_dir
from biz.dfch.specmgr.tsk.tools.create_tsk import create_tsk
from biz.dfch.specmgr.tsk.tools.list_tsk import list_tsk
from biz.dfch.specmgr.txt.models.v1 import TxtDocument, TxtFrontmatter
from biz.dfch.specmgr.txt.models.v1.frontmatter import _ALLOWED_STATUSES as _TXT_ALLOWED_STATUSES
from biz.dfch.specmgr.txt.tools._paths import TxtNotFoundError, txt_base_dir
from biz.dfch.specmgr.txt.tools.create_txt import create_txt
from biz.dfch.specmgr.txt.tools.list_txt import list_txt
from biz.dfch.specmgr.uc.models.v2 import UcDocument, UcFrontmatter
from biz.dfch.specmgr.uc.models.v2.frontmatter import _ALLOWED_STATUSES as _UC_ALLOWED_STATUSES
from biz.dfch.specmgr.uc.tools._paths import UcNotFoundError, uc_base_dir
from biz.dfch.specmgr.uc.tools.create_uc import create_uc
from biz.dfch.specmgr.uc.tools.list_uc import list_uc
from biz.dfch.specmgr.vcr.models.v1 import VcrDocument, VcrFrontmatter
from biz.dfch.specmgr.vcr.models.v1.frontmatter import _ALLOWED_STATUSES as _VCR_ALLOWED_STATUSES
from biz.dfch.specmgr.vcr.tools._paths import VcrNotFoundError, vcr_base_dir
from biz.dfch.specmgr.vcr.tools.create_vcr import create_vcr
from biz.dfch.specmgr.vcr.tools.list_vcr import list_vcr

set_status_module = importlib.import_module("biz.dfch.specmgr.general.tools.set_status")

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

_TSK_MINIMAL_BODY = textwrap.dedent(
    """\
    # Simple Task List

    - [ ] Do the first thing

    ## Recent Updates

    ### 2026-08-19 00:00:00.000Z - Kickoff

    Started the task list.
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

_GOL_MINIMAL_BODY = textwrap.dedent(
    """\
    # Competitive Engines in Consumer Vehicles

    THE company shall provide engines that are competitive in power output and fuel consumption.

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


@dataclass(frozen=True)
class _Case:
    """Per-type test data for the whole-body document types."""

    doc_type: str
    create: Callable[[str], Any]
    not_found_error: type[Exception]
    #: The domain's own frontmatter class -- the type ``set_status`` must return (feat-69).
    frontmatter_type: type
    #: The domain's own document (frontmatter+body wrapper) class -- what ``set_status`` must
    #: NOT return any more (feat-69).
    document_type: type
    minimal_body: str
    #: A value from the domain's OWN closed set (the positive vocabulary case).
    valid_status: str
    #: A value valid in one other domain but outside this one's closed set
    #: (the negative vocabulary case).
    invalid_status: str
    #: The domain's own closed set (the source of truth, imported above).
    allowed_statuses: frozenset[str]


_CASES: list[_Case] = [
    _Case(
        doc_type="req",
        create=create_req,
        not_found_error=ReqNotFoundError,
        frontmatter_type=ReqFrontmatter,
        document_type=ReqDocument,
        minimal_body=_REQ_MINIMAL_BODY,
        # feat-108-fsm Phase 110: req's own state machine is enforced, so the positive case must
        # be a transition the table allows from a freshly created document's ``draft`` status --
        # ``draft`` -> ``proposed`` (``draft`` -> ``accepted`` is rejected by the machine).
        valid_status="proposed",
        invalid_status="open",
        allowed_statuses=_REQ_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="uc",
        create=create_uc,
        not_found_error=UcNotFoundError,
        frontmatter_type=UcFrontmatter,
        document_type=UcDocument,
        minimal_body=_UC_MINIMAL_BODY,
        # feat-108-fsm Phase 120: uc's own state machine is enforced, so the positive case must
        # be a transition the table allows from a freshly created document's ``draft`` status --
        # ``draft`` -> ``proposed`` (``draft`` -> ``accepted`` is rejected by the machine).
        valid_status="proposed",
        invalid_status="implemented",
        allowed_statuses=_UC_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="tsk",
        create=create_tsk,
        not_found_error=TskNotFoundError,
        frontmatter_type=TskFrontmatter,
        document_type=TskDocument,
        minimal_body=_TSK_MINIMAL_BODY,
        valid_status="active",
        invalid_status="implemented",
        allowed_statuses=_TSK_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="qa",
        create=create_qa,
        not_found_error=QaNotFoundError,
        frontmatter_type=QaFrontmatter,
        document_type=QaDocument,
        minimal_body=_QA_MINIMAL_BODY,
        valid_status="active",
        invalid_status="implemented",
        allowed_statuses=_QA_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="prb",
        create=create_prb,
        not_found_error=PrbNotFoundError,
        frontmatter_type=PrbFrontmatter,
        document_type=PrbDocument,
        minimal_body=_PRB_MINIMAL_BODY,
        valid_status="active",
        invalid_status="implemented",
        allowed_statuses=_PRB_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="gol",
        create=create_gol,
        not_found_error=GolNotFoundError,
        frontmatter_type=GolFrontmatter,
        document_type=GolDocument,
        minimal_body=_GOL_MINIMAL_BODY,
        # feat-108-fsm Phase 120: gol's own state machine is enforced, so the positive case must
        # be a transition the table allows from a freshly created document's ``draft`` status --
        # ``draft`` -> ``proposed`` (``draft`` -> ``accepted`` is rejected by the machine).
        valid_status="proposed",
        invalid_status="open",
        allowed_statuses=_GOL_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="rsk",
        create=create_rsk,
        not_found_error=RskNotFoundError,
        frontmatter_type=RskFrontmatter,
        document_type=RskDocument,
        minimal_body=_RSK_MINIMAL_BODY,
        valid_status="mitigating",
        invalid_status="implemented",
        allowed_statuses=_RSK_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="dec",
        create=create_dec,
        not_found_error=DecNotFoundError,
        frontmatter_type=DecFrontmatter,
        document_type=DecDocument,
        minimal_body=_DEC_MINIMAL_BODY,
        # feat-108-fsm Phase 120: dec's own state machine is enforced, so the positive case must
        # be a transition the table allows from a freshly created document's ``draft`` status --
        # ``draft`` -> ``proposed`` (``draft`` -> ``accepted`` is rejected by the machine).
        valid_status="proposed",
        invalid_status="implemented",
        allowed_statuses=_DEC_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="sop",
        create=create_sop,
        not_found_error=SopNotFoundError,
        frontmatter_type=SopFrontmatter,
        document_type=SopDocument,
        minimal_body=_SOP_MINIMAL_BODY,
        # feat-108-fsm Phase 120: sop's own state machine is enforced, so the positive case must
        # be a transition the table allows from a freshly created document's ``draft`` status --
        # ``draft`` -> ``approved`` (``draft`` -> ``active`` is rejected by the machine).
        valid_status="approved",
        invalid_status="implemented",
        allowed_statuses=_SOP_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="vcr",
        create=create_vcr,
        not_found_error=VcrNotFoundError,
        frontmatter_type=VcrFrontmatter,
        document_type=VcrDocument,
        minimal_body=_VCR_MINIMAL_BODY,
        valid_status="progress",
        invalid_status="accepted",
        allowed_statuses=_VCR_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="sysrs",
        create=create_sysrs,
        not_found_error=SysrsNotFoundError,
        frontmatter_type=SysrsFrontmatter,
        document_type=SysrsDocument,
        minimal_body=_SYSRS_MINIMAL_BODY,
        valid_status="review",
        invalid_status="accepted",
        allowed_statuses=_SYSRS_ALLOWED_STATUSES,
    ),
    _Case(
        doc_type="txt",
        create=create_txt,
        not_found_error=TxtNotFoundError,
        frontmatter_type=TxtFrontmatter,
        document_type=TxtDocument,
        minimal_body=_TXT_MINIMAL_BODY,
        valid_status="progress",
        invalid_status="accepted",
        allowed_statuses=_TXT_ALLOWED_STATUSES,
    ),
]

#: A well-formed but non-existent canonical UUID, for the unknown-id not-found cases.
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

#: A status string outside every domain's own closed vocabulary -- the universally-invalid input
#: the ``InvalidStatusResult``-first precedence tests in ``TestSetStatusParseFailure`` call with.
_UNIVERSALLY_INVALID_STATUS = "not-a-status"


@dataclass(frozen=True)
class _ParseFailureCase:
    """Per-domain test data for the parse-failure (Bug 1) coverage of the generic ``set_status``
    tool.

    The 11 flat-file domains; ``feat`` carries the same coverage in its own separate case
    shape (folder + ``README.md``), mirroring this module's existing split of ``feat`` out
    of the flat-file ``_CASES`` loop.
    """

    doc_type: str
    create: Callable[[str], Any]
    not_found_error: type[Exception]
    base_dir: Callable[[], Path]
    #: The domain's own ``list_<d>`` tool -- the consistency reference for ``error`` text.
    list_fn: Callable[..., Any]
    minimal_body: str
    #: A domain-valid status differing from a freshly created document's default status, so
    #: execution reaches the protected ``load_by_id`` (the pre-dispatch
    #: ``_check_status_allowed``/``InvalidStatusResult`` check passes first).
    valid_status: str


_PARSE_FAILURE_CASES: list[_ParseFailureCase] = [
    _ParseFailureCase("req", create_req, ReqNotFoundError, req_base_dir, list_req, _REQ_MINIMAL_BODY, "accepted"),
    _ParseFailureCase("uc", create_uc, UcNotFoundError, uc_base_dir, list_uc, _UC_MINIMAL_BODY, "accepted"),
    _ParseFailureCase("tsk", create_tsk, TskNotFoundError, tsk_base_dir, list_tsk, _TSK_MINIMAL_BODY, "active"),
    _ParseFailureCase("qa", create_qa, QaNotFoundError, qa_base_dir, list_qa, _QA_MINIMAL_BODY, "active"),
    _ParseFailureCase("prb", create_prb, PrbNotFoundError, prb_base_dir, list_prb, _PRB_MINIMAL_BODY, "active"),
    _ParseFailureCase("gol", create_gol, GolNotFoundError, gol_base_dir, list_gol, _GOL_MINIMAL_BODY, "accepted"),
    _ParseFailureCase("rsk", create_rsk, RskNotFoundError, rsk_base_dir, list_rsk, _RSK_MINIMAL_BODY, "mitigating"),
    _ParseFailureCase("dec", create_dec, DecNotFoundError, dec_base_dir, list_dec, _DEC_MINIMAL_BODY, "accepted"),
    _ParseFailureCase("sop", create_sop, SopNotFoundError, sop_base_dir, list_sop, _SOP_MINIMAL_BODY, "active"),
    _ParseFailureCase("vcr", create_vcr, VcrNotFoundError, vcr_base_dir, list_vcr, _VCR_MINIMAL_BODY, "progress"),
    _ParseFailureCase(
        "sysrs", create_sysrs, SysrsNotFoundError, sysrs_base_dir, list_sysrs, _SYSRS_MINIMAL_BODY, "review"
    ),
    _ParseFailureCase("txt", create_txt, TxtNotFoundError, txt_base_dir, list_txt, _TXT_MINIMAL_BODY, "progress"),
]


class TempDocsDirTestCase(unittest.TestCase):
    """Common fixture: temp dir set as the docs root via SPECMGR_DOCS_DIR."""

    def setUp(self) -> None:
        self.docs_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            mock.patch.dict(
                "os.environ",
                {DOCS_DIR_ENV_VAR: str(self.docs_root)},
            )
        )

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


class TestSetStatusWholeBodyDomains(TempDocsDirTestCase):
    """ACC-004: the whole-body domains -- status changed, ``updated`` bumped, body untouched."""

    def test_case_data_matches_the_domains_own_closed_sets(self) -> None:
        """Each ``valid_status``/``invalid_status`` pair must be exactly as claimed against the domain's own set."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                self.assertIn(case.valid_status, case.allowed_statuses)
                self.assertNotIn(case.invalid_status, case.allowed_statuses)

    def test_changes_status_bumps_updated_leaves_body_untouched(self) -> None:
        """A domain-valid status must change ``status`` on disk, bump ``updated``, and leave the raw body byte-identical."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case)
                raw_body_before = body_text(path)

                result = set_status(id=doc_id, type=case.doc_type, status=case.valid_status)

                self.assertIsInstance(result, case.frontmatter_type)
                self.assertNotIsInstance(result, case.document_type)
                self.assertFalse(hasattr(result, "body"))
                self.assertEqual(result.status, case.valid_status)
                self.assertEqual(result.id, created.id)
                self.assertEqual(result.type, case.doc_type)
                self.assertEqual(result.created, created.created)
                self.assertEqual(result.version, created.version)
                self.assertNotEqual(result.updated, created.updated)
                self.assertIsNotNone(re.fullmatch(_DATE_TIME_TIMESTAMP, result.updated))
                on_disk_metadata = frontmatter.loads(path.read_text(encoding="utf-8")).metadata
                self.assertEqual(on_disk_metadata["status"], case.valid_status)
                self.assertEqual(body_text(path), raw_body_before)

    def test_out_of_vocabulary_status_raises_validation_error_file_untouched(self) -> None:
        """A status valid in one domain but not the tested one must return a non-raising
        ``InvalidStatusResult`` (DEC b399f1ce-ed42-4929-b01c-7a57d18e8014) whose content
        identifies the rejected value and the domain's own full allowed-values list, file
        byte-identical (never raises ``pydantic.ValidationError`` any more)."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")

                result = set_status(id=created.id, type=case.doc_type, status=case.invalid_status)

                self.assertIsInstance(result, InvalidStatusResult)
                self.assertFalse(result.valid)
                self.assertEqual(result.type, case.doc_type)
                self.assertEqual(result.status, case.invalid_status)
                expected_allowed = sorted(case.allowed_statuses)
                self.assertEqual(result.allowed_values, expected_allowed)
                self.assertEqual(
                    result.message,
                    f"Invalid status '{case.invalid_status}' for type '{case.doc_type}'. "
                    f"Allowed values: {', '.join(expected_allowed)}",
                )
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_invalid_status_message_wording_pinned(self) -> None:
        """Regression (Task 3.3): the exact literal message wording must not silently drift.

        Picks the ``tsk`` case (arbitrary, any whole-body domain would do) and asserts
        ``result.message`` equals the exact expected string byte-for-byte -- no
        ``assertIn``/partial matching, so a future refactor that changes the wording fails
        loudly here instead of only being caught by a looser assertion elsewhere.
        """
        case = next(c for c in _CASES if c.doc_type == "tsk")
        created = self._seed(case, case.minimal_body)

        result = set_status(id=created.id, type=case.doc_type, status=case.invalid_status)

        expected_allowed = ", ".join(sorted(case.allowed_statuses))
        self.assertEqual(
            result.message,
            f"Invalid status '{case.invalid_status}' for type '{case.doc_type}'. Allowed values: {expected_allowed}",
        )

    def test_unknown_id_raises_domain_not_found(self) -> None:
        """An unknown id must raise the domain's own not-found error."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                self._seed(case, case.minimal_body)

                with self.assertRaises(case.not_found_error):
                    set_status(id=_MISSING_UUID, type=case.doc_type, status=case.valid_status)

    def test_same_status_is_a_noop_leaves_file_and_updated_untouched(self) -> None:
        """ACC-001: calling ``set_status`` again with the SAME status already on disk must not write.

        First call establishes ``case.valid_status`` as the current status (this write DOES
        happen and bumps ``updated`` once, since a freshly created document's default status
        won't equal ``case.valid_status``). The second call, with the same ``status``, is the
        actual no-op case under test (issue #109): the file's bytes/mtime must be unchanged
        since the first call, and the returned frontmatter must equal the first call's result.
        """
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)

                first_result = set_status(id=created.id, type=case.doc_type, status=case.valid_status)
                bytes_after_first = path.read_bytes()
                mtime_after_first = path.stat().st_mtime_ns

                second_result = set_status(id=created.id, type=case.doc_type, status=case.valid_status)

                self.assertIsInstance(second_result, case.frontmatter_type)
                self.assertEqual(second_result, first_result)
                self.assertEqual(second_result.status, first_result.status)
                self.assertEqual(second_result.updated, first_result.updated)
                self.assertEqual(path.read_bytes(), bytes_after_first)
                self.assertEqual(path.stat().st_mtime_ns, mtime_after_first)


@dataclass(frozen=True)
class _InjectionCase:
    """Per-type test data for ``_path_safety`` coverage (ACC-008), across all document types."""

    doc_type: str
    create: Callable[[str], Any]
    base_dir: Callable[[], Path]
    minimal_body: str
    valid_status: str
    #: A well-formed id of a *different* domain shape (feat-NNN-slug for the UUID domains, a UUID for feat).
    wrong_format_id: str


#: The pinned path-injection shapes (mirrors ``test_delete.py``'s own ``_TRAVERSAL_IDS``).
_TRAVERSAL_IDS = ("../x", "a/b", "a\\b", "..")

#: A well-formed feat-NNN-slug folder name (the wrong-format id for the UUID domains).
_FEAT_SLUG_ID = "feat-36-delete"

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

_INJECTION_CASES: list[_InjectionCase] = [
    _InjectionCase("req", create_req, req_base_dir, _REQ_MINIMAL_BODY, "accepted", _FEAT_SLUG_ID),
    _InjectionCase("uc", create_uc, uc_base_dir, _UC_MINIMAL_BODY, "accepted", _FEAT_SLUG_ID),
    _InjectionCase("tsk", create_tsk, tsk_base_dir, _TSK_MINIMAL_BODY, "active", _FEAT_SLUG_ID),
    _InjectionCase("qa", create_qa, qa_base_dir, _QA_MINIMAL_BODY, "active", _FEAT_SLUG_ID),
    _InjectionCase("prb", create_prb, prb_base_dir, _PRB_MINIMAL_BODY, "active", _FEAT_SLUG_ID),
    _InjectionCase("gol", create_gol, gol_base_dir, _GOL_MINIMAL_BODY, "accepted", _FEAT_SLUG_ID),
    _InjectionCase("rsk", create_rsk, rsk_base_dir, _RSK_MINIMAL_BODY, "mitigating", _FEAT_SLUG_ID),
    _InjectionCase("dec", create_dec, dec_base_dir, _DEC_MINIMAL_BODY, "accepted", _FEAT_SLUG_ID),
    _InjectionCase("sop", create_sop, sop_base_dir, _SOP_MINIMAL_BODY, "active", _FEAT_SLUG_ID),
    _InjectionCase("vcr", create_vcr, vcr_base_dir, _VCR_MINIMAL_BODY, "progress", _FEAT_SLUG_ID),
    _InjectionCase("sysrs", create_sysrs, sysrs_base_dir, _SYSRS_MINIMAL_BODY, "review", _FEAT_SLUG_ID),
    _InjectionCase("txt", create_txt, txt_base_dir, _TXT_MINIMAL_BODY, "progress", _FEAT_SLUG_ID),
    _InjectionCase("feat", create_feat, feat_base_dir, _FEAT_MINIMAL_BODY, "progress", _MISSING_UUID),
]


class TempSetStatusInjectionDirTestCase(unittest.TestCase):
    """Common fixture for ACC-008: temp dirs for SPECMGR_DOCS_DIR and SPECMGR_FEAT_DIR (mirrors
    ``test_delete.py``'s ``TempDeleteDirTestCase``, since injection coverage spans all document
    types, feat included)."""

    def setUp(self) -> None:
        self.docs_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.feat_dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            mock.patch.dict(
                "os.environ",
                {
                    DOCS_DIR_ENV_VAR: str(self.docs_root),
                    FEAT_DIR_ENV_VAR: str(self.feat_dir),
                },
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


class TestSetStatusInjection(TempSetStatusInjectionDirTestCase):
    """ACC-008: injection ids raise ValueError before any filesystem access, the seed untouched."""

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
                            set_status(id=bad_id, type=case.doc_type, status=case.valid_status)
                        self.assertEqual(path.read_text(encoding="utf-8"), before)


class TestSetStatusAssertWithinSpy(TempSetStatusInjectionDirTestCase):
    """ACC-008: ``assert_within`` is actually invoked (not just present in source) during a valid set_status."""

    def test_assert_within_is_called_with_base_dir_and_resolved_path(self) -> None:
        """For each of the whole-body domains, a valid status change must call ``assert_within(base_dir, path)``."""
        for case in _INJECTION_CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case, doc_id)
                base_dir = case.base_dir()

                with mock.patch.object(
                    set_status_module, "assert_within", wraps=set_status_module.assert_within
                ) as spy:
                    set_status(id=doc_id, type=case.doc_type, status=case.valid_status)

                spy.assert_any_call(base_dir, path)


class TestSetStatusParseFailure(TempSetStatusInjectionDirTestCase):
    """feat-170 Phase 110 (Bug 1, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f): an id whose only
    on-disk file fails to parse must return the non-raising ``ParseFailureResult`` (never the
    domain's ``XNotFoundError``) from the generic ``set_status`` tool's single protected
    ``load_by_id`` call site, with nothing written to disk -- the ``error`` carries the same
    parse defect as the domain's own ``list_<d>`` failed row for the same file (the ``get_<d>``
    precedent, DEC 9080b37c). The pre-dispatch ``_check_status_allowed``/``InvalidStatusResult``
    check runs before the lock/load and is unaffected: these tests use a valid in-vocabulary
    status so execution reaches ``load_by_id`` (an out-of-vocabulary status against a broken
    document still returns ``InvalidStatusResult`` first). ``feat`` carries the same coverage
    in its own separate case shape (folder + ``README.md``), mirroring this module's existing
    split of ``feat`` out of the flat-file ``_CASES`` loop.

    A truly-absent id still raises the domain's own not-found error (REQ-002): the 11
    flat-file domains' regression is this module's existing
    ``TestSetStatusWholeBodyDomains.test_unknown_id_raises_domain_not_found`` (unchanged by
    this phase); the ``feat`` domain's own missing-id regression -- absent from this module
    before this phase -- is added below.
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

    def test_broken_document_returns_parse_failure_result_nothing_written(self) -> None:
        """A valid in-vocabulary status change against a broken existing document must return
        ``ParseFailureResult``; the corrupted file stays byte-unchanged (no status is written)."""
        for case in _PARSE_FAILURE_CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case, doc_id)
                path.write_text(_broken_text(case.doc_type), encoding="utf-8")
                before = path.read_bytes()

                result = set_status(id=doc_id, type=case.doc_type, status=case.valid_status)

                self._assert_parse_failure_result(case.list_fn, path, doc_id, result)
                self.assertEqual(path.read_bytes(), before)

    def test_feat_broken_document_returns_parse_failure_result_nothing_written(self) -> None:
        """``feat`` (separate case shape: folder + ``README.md``)."""
        created = create_feat(_FEAT_MINIMAL_BODY)
        doc_id = created.id
        path = feat_base_dir() / doc_id / "README.md"
        path.write_text(_broken_text("feat"), encoding="utf-8")
        before = path.read_bytes()

        result = set_status(id=doc_id, type="feat", status="progress")

        self._assert_parse_failure_result(list_feat, path, doc_id, result)
        self.assertEqual(path.read_bytes(), before)

    def test_feat_missing_id_still_raises_domain_not_found(self) -> None:
        """REQ-002 regression (``feat``): a truly-absent id still raises ``FeatNotFoundError``."""
        create_feat(_FEAT_MINIMAL_BODY)

        with self.assertRaises(FeatNotFoundError):
            set_status(id=_MISSING_FEAT_ID, type="feat", status="progress")

    def test_out_of_vocabulary_status_against_broken_document_returns_invalid_status_result_first(self) -> None:
        """Round-1 post-implementation review (feat-reviewer, GAP finding): pin the documented
        ``InvalidStatusResult``-first precedence for the 11 flat-file whole-body domains.

        An out-of-vocabulary ``status`` against an existing-but-broken document must return
        the non-raising ``InvalidStatusResult`` (never a ``ParseFailureResult``, never a
        raised error): the pre-dispatch ``_check_status_allowed`` check runs before any
        domain lock is taken or file is read, so it never reaches the protected
        ``load_by_id`` -- the precedence this class's docstring, this feature's Design
        Notes (``set_status._set_status_<d>`` bullet), and DEC
        b8c9bfea-6dcf-4158-bfc5-4ec17abb842f (Option 4, Pros) document. The corrupted
        file stays byte-unchanged (no status is written).
        """
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case, doc_id)
                path.write_text(_broken_text(case.doc_type), encoding="utf-8")
                before = path.read_bytes()

                result = set_status(id=doc_id, type=case.doc_type, status=_UNIVERSALLY_INVALID_STATUS)

                self.assertIsInstance(result, InvalidStatusResult)
                self.assertFalse(result.valid)
                self.assertEqual(result.type, case.doc_type)
                self.assertEqual(result.status, _UNIVERSALLY_INVALID_STATUS)
                expected_allowed = sorted(case.allowed_statuses)
                self.assertEqual(result.allowed_values, expected_allowed)
                self.assertEqual(
                    result.message,
                    f"Invalid status '{_UNIVERSALLY_INVALID_STATUS}' for type '{case.doc_type}'. "
                    f"Allowed values: {', '.join(expected_allowed)}",
                )
                self.assertEqual(path.read_bytes(), before)

    def test_feat_out_of_vocabulary_status_against_broken_document_returns_invalid_status_result_first(self) -> None:
        """The same precedence pin, for ``feat`` (separate case shape: folder + ``README.md``)."""
        created = create_feat(_FEAT_MINIMAL_BODY)
        doc_id = created.id
        path = feat_base_dir() / doc_id / "README.md"
        path.write_text(_broken_text("feat"), encoding="utf-8")
        before = path.read_bytes()

        result = set_status(id=doc_id, type="feat", status=_UNIVERSALLY_INVALID_STATUS)

        self.assertIsInstance(result, InvalidStatusResult)
        self.assertFalse(result.valid)
        self.assertEqual(result.type, "feat")
        self.assertEqual(result.status, _UNIVERSALLY_INVALID_STATUS)
        expected_allowed = sorted(_FEAT_ALLOWED_STATUSES)
        self.assertEqual(result.allowed_values, expected_allowed)
        self.assertEqual(
            result.message,
            f"Invalid status '{_UNIVERSALLY_INVALID_STATUS}' for type 'feat'. "
            f"Allowed values: {', '.join(expected_allowed)}",
        )
        self.assertEqual(path.read_bytes(), before)


class TestSetStatusTransitionSeam(TempSetStatusInjectionDirTestCase):
    """feat-108-fsm (the cross-cutting seam, REQ-002/REQ-005, GitHub issue #108): the
    post-load/pre-write ``check_status_transition`` call is wired into the whole-body adapters
    (Phase 100). As of Phase 120 the rollout is complete: every entry of
    ``general.tools._status_fsm._STATUS_TRANSITIONS_BY_TYPE`` carries the domain's own landed
    table (``req`` since Phase 110, the remaining whole-body domains since Phase 120), and no
    entry is the ``None`` passthrough any more -- the pins below therefore drive an allowed
    transition of their own domain's landed table (``req``: ``draft`` -> ``proposed``;
    ``feat``: ``planning`` -> ``progress``), with ``feat`` -- like every other whole-body
    domain -- enforced like ``req``.

    The no-op, out-of-vocabulary, parse-failure, and path-safety order pins are this module's
    existing tests (unchanged by this phase); this class adds the seam-specific pins: the check
    is actually invoked (with the domain, the document's current on-disk status, and the
    requested target), it runs AFTER the no-op comparison (a same-status call never reaches it)
    and AFTER the pre-dispatch out-of-vocabulary channel (an out-of-vocabulary call never
    reaches it), and an allowed transition proceeds to the write with the exact return shape
    (the domain's own frontmatter, status changed). The disallowed-transition outcome itself is
    the e2e module ``test_set_status_fsm_req.py``'s subject (Phase 110).
    """

    def test_transition_check_is_wired_post_load_and_drives_an_allowed_transition_for_req(self) -> None:
        """The req adapter must call ``check_status_transition("req", <current>, <target>)`` after its
        own load/no-op and, for an allowed transition of the landed req table (``draft`` ->
        ``proposed``), proceed to the write with the exact return shape (the domain's own
        frontmatter, status changed)."""
        case = next(c for c in _CASES if c.doc_type == "req")
        created = case.create(case.minimal_body)

        with mock.patch.object(
            set_status_module, "check_status_transition", wraps=set_status_module.check_status_transition
        ) as spy:
            result = set_status(id=created.id, type=case.doc_type, status=case.valid_status)

        spy.assert_called_once_with("req", created.status, case.valid_status)
        self.assertIsInstance(result, case.frontmatter_type)
        self.assertNotIsInstance(result, case.document_type)
        self.assertEqual(result.status, case.valid_status)

    def test_transition_check_is_wired_post_load_and_drives_an_allowed_transition_for_feat(self) -> None:
        """The same, for ``feat`` (separate case shape: folder + ``README.md``, no ``language``
        parameter -- the same wiring point; the pin drives an allowed transition of the landed
        feat table, ``planning`` -> ``progress``)."""
        created = create_feat(_FEAT_MINIMAL_BODY)

        with mock.patch.object(
            set_status_module, "check_status_transition", wraps=set_status_module.check_status_transition
        ) as spy:
            result = set_status(id=created.id, type="feat", status="progress")

        spy.assert_called_once_with("feat", created.status, "progress")
        self.assertIsInstance(result, FeatFrontmatter)
        self.assertEqual(result.status, "progress")

    def test_transition_check_runs_after_the_noop_comparison(self) -> None:
        """REQ-005/ACC-005 order pin: a same-status call returns at the no-op and never reaches
        the transition check (mirrors this module's existing no-op test pattern)."""
        case = next(c for c in _CASES if c.doc_type == "req")
        created = case.create(case.minimal_body)
        first_result = set_status(id=created.id, type=case.doc_type, status=case.valid_status)

        with mock.patch.object(
            set_status_module, "check_status_transition", wraps=set_status_module.check_status_transition
        ) as spy:
            second_result = set_status(id=created.id, type=case.doc_type, status=case.valid_status)

        spy.assert_not_called()
        self.assertEqual(second_result, first_result)

    def test_out_of_vocabulary_status_still_returns_invalid_status_result_before_the_transition_check(self) -> None:
        """REQ-005/ACC-005 order pin: the pre-dispatch ``InvalidStatusResult`` channel runs before
        any adapter (and thus before the transition check) -- the spy must not see the call."""
        case = next(c for c in _CASES if c.doc_type == "req")
        created = case.create(case.minimal_body)

        with mock.patch.object(
            set_status_module, "check_status_transition", wraps=set_status_module.check_status_transition
        ) as spy:
            result = set_status(id=created.id, type=case.doc_type, status=case.invalid_status)

        self.assertIsInstance(result, InvalidStatusResult)
        spy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
