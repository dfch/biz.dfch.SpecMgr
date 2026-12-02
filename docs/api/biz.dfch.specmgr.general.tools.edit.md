# `biz.dfch.specmgr.general.tools.edit`

``@mcp.tool()`` wrapper: edit (feat-159-edit, GitHub issue #159).

The generic, cross-domain, surgical exact-match string-replacement tool for
the frontmatter-stripped body of the whole-body document types
(``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/
``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``). It dispatches on the explicit ``type``
parameter to a private per-domain adapter (``_edit_<d>``), each mirroring
the generic ``update`` tool's own adapter shape (same domain lock, same
``load_by_id``, same frontmatter carry-over with only ``updated`` bumped,
same verbatim persistence via the domain's own ``write_<d>_file``, same
domain ``XNotFoundError``, same doc-cache warm) with a different in-lock
sequence: the domain lock is held **across the entire read -> match ->
validate -> write**, because the match runs against *on-disk* content
(unlike ``update``'s whole-body mode, which validates client-supplied
content before taking the lock) -- reading the body outside the lock would
be a TOCTOU race.

``feat`` is the one domain whose adapter (``_edit_feat``) diverges from
every other domain's identical shape in how it resolves ``id``: via
``feat.tools._paths``'s bespoke folder-per-document shortcut, not a
file-per-document directory scan (see
``.specmgr/feat/feat-31-feature/README.md`` Design Notes, "Addressing").

The ``svg`` adapter (``_edit_svg``, feat-275-svg Task 150.110) has the shape of
every UUID domain's adapter, but the body it matches against is the SVG file
without the specmgr ``metadata`` block (the text ``get_svg(raw=True)``
returns), so ``old_str`` never matches inside the block (``old_str=
'id="specmgr"'`` finds no match); stage 2 removes one block the replacement
may have brought in unread (feat-275 REQ-012), composes the edited body with
the carried-over frontmatter in the canonical block and validates the complete
text in full (a result without a root ``title`` is a ``ValidateResult``), and
only then is the file replaced atomically (feat-275 REQ-005, REQ-015,
ACC-010).

The signature and the stage-1 runtime error strings mirror the OpenCode
``edit`` tool (parity pinned to opencode dev commit
``236cfcbbc31530fde6a9e65318703f40adad8455``,
``packages/opencode/src/tool/edit.ts`` ``replace()``; see the feature
README's Design Notes): the exact-match semantics, the optional
``replace_all`` flag, and the four verbatim stage-1 messages (the
identical-input guard, the empty-``old_str`` guard -- OC's ``write``
reference adapted to specmgr's ``update`` --, the not-found message, and
the multiple-matches message). OC's 9-stage fuzzy matcher chain -- and its
``isDisproportionateMatch`` refusal guard, which exists only to police
those fuzzy stages -- is deliberately not replicated: this tool is
exact-match only.

**2-fold contract (REQ-003).** The edited document is written to disk only
if both stages pass: stage 1 (match) counts exact ``old_str`` occurrences
in the on-disk body -- zero -> the OC not-found ``ValueError``, more than
one without ``replace_all`` -> the OC multiple-matches ``ValueError`` --
then stage 2 validates the *edited* body as a whole document via
``<Domain>.from_text(format_text(edited))`` under ``wrap_tool_errors``.
The disk write via ``write_<d>_file`` happens strictly after stage 2
succeeds; on any failure (either stage) nothing is written and the file is
byte-unchanged.

**Stage-1 errors are plain ``ValueError``s (REQ-002/REQ-008, D3).** The
four stage-1 failures (identical input, empty ``old_str``, not found,
multiple matches) each raise a plain ``ValueError`` carrying the OC message
verbatim with **no** ``domain tool (channel)`` wrap prefix -- they are
client-controlled-input guards (the ``update`` tool's coordinate-guard
precedent), not document-structure failures; ``wrap_tool_errors`` applies
to stage 2 only, exactly as in ``update``. The two match-stage strings,
quoted verbatim from the pinned commit (parity targets the *runtime*
strings -- OC's own tool description text promises different messages that
its runtime never throws)::

    Could not find oldString in the file. It must match exactly, including whitespace, indentation, and line endings.
    Found multiple matches for oldString. Provide more surrounding context to make the match unique.

**Byte-exact matching (REQ-009, D2).** Matching is pure byte-exact over
the frontmatter-stripped body text the shared ``body_text`` helper returns
(the same text ``get_<d>(id, raw=True)`` returns): no line-ending
normalization (OC's file-dominant-EOL conversion is deliberately not
replicated -- an ``old_str`` containing a ``\n`` will not match a CRLF
body), no BOM handling (UTF-8, like every other tool), no fuzzy/regex
fallback. ``replace_all`` rewrites every exact occurrence; an empty
``new_str`` (a pure deletion, REQ-001, D1) is legal iff stage 2 validates
the result.

**Explicit type check (REQ-004, D4).** Unlike ``update``/``delete``/
``set_classification`` -- whose dispatch-table lookup raises a
``KeyError`` for an unknown ``type`` -- the public :func:`edit` raises an
explicit ``ValueError`` for an unknown ``type`` before dispatch, following
the generic ``validate`` tool's own precedent (DEC
078bf395-0a5f-4afd-84f6-b7a2191a00e6).

**Persistence (REQ-006).** On success the existing frontmatter is carried
over with only ``updated`` bumped (via ``now_timestamp()``), the edited
body is persisted verbatim via the domain's own ``write_<d>_file`` (no
mdformat reformat on write -- ``format_text`` is applied during validation
only, exactly like ``update``; "verbatim" is additionally modulo the
python-frontmatter ``YAMLHandler``'s trailing-whitespace strip on
serialization, the inherited ``_write.py`` caveat identical to
``update``), the domain doc cache is warmed via the domain's own
``read_<d>`` (the feat-107-doc-cache precedent), and the updated
frontmatter only is returned (no body).

**Non-raising failure channels (feat-170-update-edit-parse-failure, GitHub
issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- case 4 of the DEC
519d1206-4d2a-4500-9046-6db635209996 non-raising, structured-result
workaround chain).** Two failures now return a structured result instead
of raising, with nothing written in either case. (1) On a target ``id``
whose only matching on-disk file fails to parse, every adapter returns the
non-raising :class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
(``error``/``path``/``id``) instead of raising the domain's own
``XNotFoundError``: the adapter catches the ``load_by_id`` failure (inside
the domain lock, before the match stage ever runs), probes the domain's
existing parse-failure lookup (:func:`general.tools._doc_paths.
find_parse_failure` for every whole-body domain except ``feat``, called with the domain's
own cache-backed ``read_<d>`` as ``read_fn``;
:func:`feat.tools._paths.find_feat_parse_failure` for ``feat``), and
returns the result when the probe finds a name-matching broken file (the
probed path passes the same ``_path_safety.assert_within`` guard the
primary load path applies, mirroring every ``get_<d>``'s own branch). The
``error`` text is byte-identical to the domain's ``list_<d>`` failed row's
``error`` for the same file (identical field path and cause, including the
trailing pydantic documentation line -- feat-162-doc-cache-exception-footer,
GitHub issue #162, fixed ``DocCache``'s exception reconstruction to preserve
that footer on a warm re-raise). A truly-absent ``id`` (no file on
disk matches at all) still raises the domain's own not-found error
unchanged. (2) A stage-2 content-validation failure on the *edited* body
returns the non-raising :class:`~biz.dfch.specmgr.general.models.
ValidateResult` (``valid=False``, ``errors=[...]``) instead of raising
``AssertionError``/``pydantic.ValidationError`` -- the single
``errors[].message`` is the enriched exception text capped exactly as the
generic ``validate`` tool caps it (300 chars via
:func:`models.md._markdown.snippet`, feat-110), mirroring ``validate``
exactly (the shared ``_CAUGHT_EXCEPTIONS`` tuple defined in
:mod:`~biz.dfch.specmgr.general.models.validate_result` and re-exported by
``general.tools.validate``). Stage-1's OC-parity ``ValueError``s (identical input, empty
``old_str``, not found, multiple matches) and every pre-dispatch
caller-usage ``ValueError`` (invalid ``id`` shape, unknown ``type``)
are never caught and still raise exactly as before.

**Safety (REQ-005).** The public :func:`edit` validates ``id`` via
``_path_safety.validate_id`` before any filesystem access (a
``ValueError`` before any file access -- mirroring the generic ``update``
tool's own guard), and every adapter confines the resolved path to the
domain's own base directory with ``_path_safety.assert_within`` after
``load_by_id``, inside the domain lock.

OC's read-before-edit enforcement is a *client* session-state convention
in OC; no server-side counterpart is replicated (nothing is enforced
here), and the tool description instead documents the convention to read
the current body via ``get_<d>(id, raw=True)`` before editing.

The parameter is intentionally named ``type`` (it matches the frontmatter
field vocabulary the client already knows); no enabled ruff rule objects
to the builtin shadow. The union return type is annotation-only -- the
MCP input schema is built from the parameters, and the SDK serializes
whichever concrete frontmatter model is returned.

## Functions

### `_edit_dec(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'DecFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the decision identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``dec_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_dec_file``,
``DecNotFoundError``).

**Language variants (feat-197-i18n Phase 120, DEC 38efdb66 items 2/5).**
``language`` (the caller's already-guarded value; default ``"en"``,
byte-identical to the pre-i18n adapter) selects the variant file: the
id is scanned for in ``dec_base_dir(language)``, the lock is the
variant's own (``dec_lock(dec_lock_key(id_, language))``), the stage-1 match runs
against that variant's on-disk body, the stage-2 validation of the
edited body goes through the variant's heading table
(:func:`~biz.dfch.specmgr.dec.models.v1.parse_dec_body`), and only that
one file is written -- the EN document stays untouched.


### `_edit_feat(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool') -> 'FeatFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the feature identified by ``id_``.

Mirror of :func:`_edit_dec`'s shape (same ``feat_lock``, ``load_by_id``,
``write_feat_file``, ``FeatNotFoundError``) with one feat-only
divergence (see the module docstring): ``id_`` resolves via
``feat.tools._paths``'s bespoke folder-per-document shortcut (through
``load_by_id``/``feat_base_dir``), not a file-per-document directory scan.


### `_edit_gol(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'GolFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the goal identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``gol_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_gol_file``,
``GolNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``gol_base_dir(language)``, the lock is the
variant's own (``gol_lock(gol_lock_key(id_, language))``), the stage-1 match runs against that
variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
heading table (:func:`~biz.dfch.specmgr.gol.models.v1.parse_gol_body`), and only that one file
is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
non-default ``language`` call.


### `_edit_prb(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'PrbFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the problem statement identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``prb_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_prb_file``,
``PrbNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``prb_base_dir(language)``, the lock is the
variant's own (``prb_lock(prb_lock_key(id_, language))``), the stage-1 match runs against that
variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
heading table (:func:`~biz.dfch.specmgr.prb.models.v1.parse_prb_body`), and only that one file
is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
non-default ``language`` call.


### `_edit_qa(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'QaFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the QA document identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``qa_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_qa_file``,
``QaNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``qa_base_dir(language)``, the lock is the
variant's own (``qa_lock(qa_lock_key(id_, language))``), the stage-1 match runs against that
variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
heading table (:func:`~biz.dfch.specmgr.qa.models.v2.parse_qa_body`), and only that one file is
written -- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
``language`` call.


### `_edit_req(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'ReqFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the requirement identified by ``id_``.

Mirror of the generic ``update`` tool's own ``_update_req`` adapter
shape (same ``req_lock``, ``load_by_id``, frontmatter carry-over with
only ``updated`` bumped, ``write_req_file``, ``ReqNotFoundError``) with
the edit-specific in-lock sequence (see the module docstring): the
domain lock is held across the entire read -> match -> validate ->
write, stage 1 is the domain-agnostic :func:`_match_and_replace` over
:func:`body_text(path)`, and stage 2 validates the *edited* body as a
whole document before the verbatim persist and the cache warm. Failure
returns (see the module docstring): a target ``id`` whose only matching
on-disk file fails to parse yields the non-raising ``ParseFailureResult``
instead of ``ReqNotFoundError`` (a truly-absent id still raises), and a
stage-2 content-validation failure of the edited body yields the
non-raising ``ValidateResult(valid=False, ...)`` instead of
``AssertionError``/``pydantic.ValidationError``.

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``req_base_dir(language)``, the lock is the
variant's own (``req_lock(req_lock_key(id_, language))``), the stage-1 match runs against that
variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
heading table (:func:`~biz.dfch.specmgr.req.models.v1.parse_req_body`), and only that one file
is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
non-default ``language`` call.


### `_edit_rsk(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'RskFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the risk identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``rsk_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_rsk_file``,
``RskNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``rsk_base_dir(language)``, the lock is the
variant's own (``rsk_lock(rsk_lock_key(id_, language))``), the stage-1 match runs against that
variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
heading table (:func:`~biz.dfch.specmgr.rsk.models.v1.parse_rsk_body`), and only that one file
is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
non-default ``language`` call.


### `_edit_set(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'SetFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the set document identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``set_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_set_file``,
``SetNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``set_base_dir(language)``, the lock is the
variant's own (``set_lock(set_lock_key(id_, language))``), the stage-1 match runs against
that variant's on-disk body, the stage-2 validation of the edited body goes through the
variant's heading table (:func:`~biz.dfch.specmgr.set.models.v1.parse_set_body`), and only
that one file is written -- the EN document (bytes, ``updated``, cache entry) is never touched
by a non-default ``language`` call.


### `_edit_sop(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'SopFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the SOP identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``sop_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_sop_file``,
``SopNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``sop_base_dir(language)``, the lock is the
variant's own (``sop_lock(sop_lock_key(id_, language))``), the stage-1 match runs against that
variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
heading table (:func:`~biz.dfch.specmgr.sop.models.v1.parse_sop_body`), and only that one file
is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
non-default ``language`` call.


### `_edit_svg(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'SvgFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the body of the ``svg`` document ``id_``.

The shape of :func:`_edit_set` (same lock, ``load_by_id``, ``ParseFailureResult`` channel,
stage-1 match, frontmatter carry-over with only ``updated`` bumped, ``ValidateResult``
channel, cache warming), with the differences the ``svg`` format forces (feat-275-svg Task
150.110, REQ-003, REQ-005, REQ-012, REQ-015): stage 1 matches against the stored body, the file
without its specmgr block (``svg.tools._write.stored_body``, the text ``get_svg(raw=True)``
returns), so ``old_str`` never matches inside the block; stage 2 removes one block the edited
body may hold unread (two blocks, or ``id="specmgr"`` on another element, are a content
failure, exactly as for ``update``), composes the body with the new frontmatter in the
canonical block and validates the complete text in full (``svg.tools._write.compose_body``);
only then is the file replaced atomically (``write_svg_file``). The file differs from its
previous text only in the block and in the replaced text (ACC-010).

**Language variants (feat-197-i18n, REQ-019).** ``language`` (the caller's already-guarded
value; default ``"en"``) selects the variant file: the id is scanned for in
``svg_base_dir(language)``, the lock is the variant's own, the match runs against that
variant's body, and only that one file is written. ``svg`` applies no heading mapping.


### `_edit_sysrs(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'SysrsFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the System Requirements Specification for ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``sysrs_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped,
``write_sysrs_file``, ``SysrsNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``sysrs_base_dir(language)``, the lock is the
variant's own (``sysrs_lock(sysrs_lock_key(id_, language))``), the stage-1 match runs against
that variant's on-disk body, the stage-2 validation of the edited body goes through the
variant's heading table (:func:`~biz.dfch.specmgr.sysrs.models.v1.parse_sysrs_body`), and only
that one file is written -- the EN document (bytes, ``updated``, cache entry) is never touched
by a non-default ``language`` call.


### `_edit_tsk(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'TskFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the task list identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``tsk_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_tsk_file``,
``TskNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``tsk_base_dir(language)``, the lock is the
variant's own (``tsk_lock(tsk_lock_key(id_, language))``), the stage-1 match runs against that
variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
heading table (:func:`~biz.dfch.specmgr.tsk.models.v1.parse_tsk_body`), and only that one file
is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
non-default ``language`` call.


### `_edit_txt(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'TxtFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the free-form text document identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``txt_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_txt_file``,
``TxtNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``txt_base_dir(language)``, the lock is the
variant's own (``txt_lock(txt_lock_key(id_, language))``), the stage-1 match runs against
that variant's on-disk body, the stage-2 validation of the edited body goes through the
variant's heading table (:func:`~biz.dfch.specmgr.txt.models.v1.parse_txt_body`), and only
that one file is written -- the EN document (bytes, ``updated``, cache entry) is never touched
by a non-default ``language`` call.


### `_edit_uc(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'UcFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the use case identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``uc_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_uc_file``,
``UcNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``uc_base_dir(language)``, the lock is the
variant's own (``uc_lock(uc_lock_key(id_, language))``), the stage-1 match runs against that
variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
heading table (:func:`~biz.dfch.specmgr.uc.models.v2.parse_uc_body`), and only that one file is
written -- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
``language`` call.


### `_edit_vcr(id_: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool', language: 'str' = 'en') -> 'VcrFrontmatter | ParseFailureResult | ValidateResult'`

Surgically replace exact occurrences of ``old_str`` in the verification case record identified by ``id_``.

Mirror of :func:`_edit_req`'s shape (same ``vcr_lock``, ``load_by_id``,
frontmatter carry-over with only ``updated`` bumped, ``write_vcr_file``,
``VcrNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``vcr_base_dir(language)``, the lock is the
variant's own (``vcr_lock(vcr_lock_key(id_, language))``), the stage-1 match runs against that
variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
heading table (:func:`~biz.dfch.specmgr.vcr.models.v1.parse_vcr_body`), and only that one file
is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
non-default ``language`` call.


### `_match_and_replace(body: 'str', old_str: 'str', new_str: 'str', replace_all: 'bool') -> 'str'`

Stage 1 of the 2-fold edit contract: byte-exact match and replace (REQ-009, D2).

Domain-agnostic: the per-domain ``_edit_<d>`` adapters call this on the
on-disk body text (:func:`body_text`'s result -- the same text
``get_<d>(id, raw=True)`` returns) and stage-2-validate, persist, and
cache-warm the returned edited body themselves.

Counts exact ``old_str`` occurrences in ``body``: zero occurrences
raises the OC not-found ``ValueError`` verbatim (REQ-002, the pinned
string quoted in the module docstring); more than one occurrence
without ``replace_all`` raises the OC multiple-matches ``ValueError``
verbatim. Matching is pure byte-exact -- no line-ending normalization
(an ``old_str`` containing a ``\n`` will not match a CRLF body), no
BOM handling, no fuzzy/regex fallback. A successful match is applied
via ``str.replace`` (``count=1`` for the single rewrite, no ``count``
for ``replace_all``); an empty ``new_str`` (a pure deletion, REQ-001)
is legal here -- its validity is stage 2's job. The raised
``ValueError``s are plain, with no ``domain tool (channel)`` wrap
prefix (D3).

Parameters
----------
body:
    The current frontmatter-stripped on-disk body text.
old_str:
    The exact text to find (byte-exact; never empty -- the public
    :func:`edit` guard rejects an empty ``old_str`` before dispatch).
new_str:
    The replacement text; the empty string deletes the match(es).
replace_all:
    ``True``: rewrite every exact occurrence. ``False``: the match must
    be unique (exactly one occurrence), else the multiple-matches
    error.

Returns
-------
str
    The edited body text (one replacement applied, or all of them when
    ``replace_all``).

Raises
------
ValueError
    ``old_str`` is not found at all, or is found more than once while
    ``replace_all`` is ``False`` -- the OC message verbatim, plain (no
    wrap prefix), nothing written.


### `edit(id: 'str', type: 'Literal[*WHOLE_BODY_DOMAINS,]', old_str: 'str', new_str: 'str', replace_all: 'bool' = False, language: 'str' = 'en') -> '_EditFrontmatter'`

Surgically replace a byte-exact occurrence of ``old_str`` in an existing document's body.

Cross-domain generic for the whole-body document types
(``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/
``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``; for ``svg`` the body is the file without its
specmgr block, see the module docstring); dispatches on ``type`` to the domain's own
private adapter (same lock, same id resolution, same frontmatter
carry-over, same verbatim persistence, same domain not-found error).
The signature and the stage-1 runtime error strings mirror the
OpenCode ``edit`` tool (parity pinned in the module docstring).

**Stage 1 (match).** ``old_str`` is counted byte-exactly in the
current frontmatter-stripped on-disk body (the text
``get_<d>(id, raw=True)`` returns): no line-ending normalization, no
BOM handling, no fuzzy/regex fallback. Zero occurrences raise the OC
not-found ``ValueError`` verbatim; more than one occurrence raises the
OC multiple-matches ``ValueError`` verbatim unless ``replace_all`` is
``True``, in which case every exact occurrence is rewritten. An empty
``new_str`` (a pure deletion, REQ-001) is legal iff stage 2 validates
the result.

**Stage 2 (validate).** The *edited* body is validated as a whole
document via the domain body model's ``from_text(format_text(edited))``
under ``wrap_tool_errors``; a structural (``AssertionError``) or
field/cross-field (``pydantic.ValidationError``) failure returns the
non-raising ``ValidateResult(valid=False, ...)`` (the single
``errors[].message`` capped at 300 chars exactly as the generic
``validate`` tool caps it, feat-110 -- feat-170-update-edit-parse-
failure, GitHub issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f,
case 4 of the DEC 519d1206 chain), with nothing written in either case.

**2-fold write (REQ-003).** The disk write happens strictly after both
stages pass: the domain lock is held across the entire read -> match ->
validate -> write sequence (the match is against on-disk content, so
reading it outside the lock would be a TOCTOU race -- unlike
``update``'s whole-body mode, which validates client-supplied content
before taking the lock), the existing frontmatter is carried over with
every field preserved except ``updated`` (bumped to the current
date+time timestamp, via ``general.tools._timestamps.now_timestamp()``),
the edited body is persisted verbatim (no mdformat reformat on write --
``format_text`` is applied during validation only, exactly like
``update``), the domain doc cache is warmed via the domain's own
``read_<d>`` (the feat-107-doc-cache precedent), and the updated
frontmatter only is returned (no body). On any failure (either stage)
nothing is written and the file is byte-unchanged.

Safety (REQ-005): ``id`` is validated via ``_path_safety.validate_id``
**before** any filesystem access, so a path-injection attempt or a
wrong-format id is a ``ValueError`` raised before dispatch; an unknown
``type`` is likewise an explicit ``ValueError`` before dispatch
(REQ-004, D4 -- the generic ``validate`` tool's precedent, a deliberate
divergence from ``update``'s inherited ``KeyError``); the
identical-input and empty-``old_str`` guards (the OC messages verbatim,
plain ``ValueError``s with no wrap prefix, REQ-008) fire after them and
still before any filesystem access. Each adapter additionally confines
the resolved path to the domain's own base directory with
``_path_safety.assert_within`` inside the lock -- defense-in-depth
against any future gap in the id validation.

OC's read-before-edit enforcement is a client session-state convention
(no server-side counterpart is replicated): read the current body via
the corresponding ``get_<d>(id, raw=True)`` before calling this tool.
The YAML frontmatter is never addressable (body only); use the generic
``update`` tool for a whole-body or line-range replacement instead.

Parameters
----------
id:
    The document's specmgr-assigned identifier.
type:
    The document type / domain: one of ``req``, ``uc``, ``tsk``,
    ``qa``, ``prb``, ``gol``, ``rsk``, ``dec``, ``sop``, ``feat``,
    ``vcr``, ``sysrs``, ``txt``, ``set``, ``svg``.
old_str:
    The exact text to find in the current frontmatter-stripped on-disk
    body (byte-exact, including whitespace, indentation, and line
    endings); never empty (the empty-``old_str`` guard) and never
    identical to ``new_str`` (the identical-input guard).
new_str:
    The replacement text; the empty string is a pure deletion (legal
    iff the edited body still validates as a whole document).
replace_all:
    ``False`` (default): ``old_str`` must match exactly once (multiple
    matches are an error). ``True``: every exact occurrence is
    rewritten.
language:
    The language variant to edit (feat-197-i18n Phase 120, DEC
    38efdb66 items 1/2/5/6): ``"en"`` (the default, same as omitting
    it) edits the document of the default language (``en``), in the
    ``docs/<type>/en/<shard>/`` directory; any other ISO 639-1-shaped lowercase two-letter code
    (e.g. ``"de"``) edits that language's variant, located by id-scan
    of ``docs/<type>/{language}/``: ``old_str`` is matched against that
    variant's own on-disk body, the edited body is validated through
    that language's heading-mapping table, and only that one file is
    written -- the EN document's bytes, ``updated`` timestamp, and
    cache entry stay untouched. Shape-guarded before any filesystem
    access (like ``id``). Every whole-body ``type`` except ``feat`` supports a non-default language
    (``feat`` is always English: a non-default language for it raises a
    ``ValueError``).

Returns
-------
ReqFrontmatter | UcFrontmatter | TskFrontmatter | QaFrontmatter | PrbFrontmatter |
GolFrontmatter | RskFrontmatter | DecFrontmatter | FeatFrontmatter | SopFrontmatter |
VcrFrontmatter | SysrsFrontmatter | TxtFrontmatter | SetFrontmatter | SvgFrontmatter |
ParseFailureResult | ValidateResult
    On success, the updated document's frontmatter only (no body) of the
    dispatched domain type (``updated`` bumped); use the corresponding
    ``get_<d>`` tool to fetch the full document afterward. On a target
    ``id`` whose only matching on-disk file fails to parse, a non-raising
    :class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
    (``error``/``path``/``id``) instead of the domain's not-found error --
    ``error`` is byte-identical to the domain's ``list_<d>`` failed row's
    ``error`` for the same file (identical field path and cause, including
    the trailing pydantic documentation line; DEC
    9080b37c-82b3-4f63-81f1-79641d0bf14c). On a stage-2 content-validation
    failure of the edited body, a non-raising
    :class:`~biz.dfch.specmgr.general.models.ValidateResult`
    (``valid=False``, ``errors=[{message}]``) with the single
    ``errors[].message`` capped at 300 chars exactly as the generic
    ``validate`` tool caps it (feat-110), instead of
    ``AssertionError``/``pydantic.ValidationError``. Nothing is written in
    either failure case (feat-170-update-edit-parse-failure, GitHub issue
    #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- case 4 of the DEC
    519d1206-4d2a-4500-9046-6db635209996 non-raising, structured-result
    workaround chain).

Raises
------
ValueError
    ``id`` is a path-injection attempt or not in the dispatched
    domain's own format (raised before any filesystem access);
    ``type`` is not one of the supported domains
    (raised before dispatch, REQ-004 -- any
    unknown type is rejected first by ``validate_id``'s own
    message); ``old_str`` is
    identical to ``new_str`` or empty (raised before any filesystem
    access); or the stage-1 match fails -- ``old_str`` not found, or
    multiple matches without ``replace_all`` (raised under the domain
    lock after the on-disk body is read). All four guard/stage-1
    ``ValueError``s carry the OC message verbatim with no
    ``domain tool (channel)`` wrap prefix (REQ-002/REQ-008). Nothing
    is written in any of these cases. Also raised, before any filesystem
    access, for a malformed ``language`` (not an ISO 639-1-shaped
    lowercase two-letter code), a non-default ``language`` with ``type`` ``feat`` (always English), or a non-
    default ``language`` without a packaged heading-mapping table.
ReqNotFoundError / UcNotFoundError / TskNotFoundError / QaNotFoundError /
PrbNotFoundError / GolNotFoundError / RskNotFoundError / DecNotFoundError /
FeatNotFoundError / SopNotFoundError / VcrNotFoundError / SysrsNotFoundError /
TxtNotFoundError / SetNotFoundError / SvgNotFoundError
    The target id is truly absent (no file on disk matches it at all) --
    the domain's own not-found error, unchanged from the per-domain tools.
    An existing-but-broken document returns the non-raising
    ``ParseFailureResult`` instead, and a stage-2 content-validation
    failure of the edited body returns the non-raising ``ValidateResult``
    instead (both see Returns).

