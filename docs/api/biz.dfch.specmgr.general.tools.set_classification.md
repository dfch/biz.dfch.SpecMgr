# `biz.dfch.specmgr.general.tools.set_classification`

``@mcp.tool()`` wrapper: set_classification (feat-56-classification, Phase 2).

The generic, cross-domain classification-change tool for the
whole-body document types
(``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``).

It dispatches on the explicit ``type`` parameter to a private per-domain
adapter (``_set_classification_<d>``), each shaped exactly like
``set_status.py``'s corresponding ``_set_status_<d>`` adapter (same domain
lock, same ``load_by_id``, same ``_path_safety.assert_within`` guard, same
raw-body re-read via the established ``frontmatter.loads(...).content``
mechanism and verbatim re-persistence) but replacing ``classification``
instead of ``status`` in the reconstructed frontmatter. ``sop`` is built
dispatch-only from day one (DEC 36905d5b-8057-4294-8665-c7eed5534db0), so
its ``_set_classification_sop`` adapter was written directly in this shape
rather than ported from any retired per-domain tool -- true of every
adapter in this module, since ``set_classification`` itself is new
(there was never a per-domain ``set_classification_<d>`` tool to port).

The ``feat`` adapter (``_set_classification_feat``) diverges from every
other whole-body domain's identical shape in the same way
``_update_feat``/``_set_status_feat`` do: it resolves ``id`` via
``feat.tools._paths``'s bespoke folder-per-document shortcut, not a
file-per-document directory scan (see ``.specmgr/feat/feat-31-feature/README.md``
Design Notes). It bumps ``updated`` to the same shared date+time timestamp
(via ``general.tools._timestamps.now_timestamp()``) as every other domain.

The ``svg`` adapter (``_set_classification_svg``, feat-275-svg Task 140.110)
rewrites the specmgr ``metadata`` block of the SVG file only, exactly like
``set_status``'s ``_set_status_svg``, so the body stays byte-identical; a
``classification`` that cannot be written into an SVG file as XML (the CDATA
end marker ``]]>``, or a character XML 1.0 does not allow) is a caller-usage
``ValueError`` raised by :func:`set_classification` before any file access
(feat-275 REQ-015, ACC-011), as is one that would make the specmgr block larger
than its limit of 64 KiB (feat-275 Task 250.110: measured with a provisional
frontmatter before any file access, and again with the exact new frontmatter
before the stored file is read for the rewrite).

The parameter is intentionally named ``type`` (it matches the frontmatter
field vocabulary the client already knows); no enabled ruff rule objects
to the builtin shadow. The union return type is annotation-only -- the MCP
input schema is built from the parameters, and the SDK serializes
whichever concrete document is returned.

Blank/whitespace-only ``classification`` values clear the field back to
``None``/absent automatically: the domain's ``XFrontmatter`` inherits the
shared ``MarkdownFrontmatter``'s own blank-to-``None`` validator
(feat-56-classification Phase 1), so the raw string is passed through to
the ``XFrontmatter(**fm_data)`` reconstruction unmodified -- no
special-casing for blank input lives in this module.

No ``create_<d>`` tool accepts a ``classification`` argument (explicitly
rejected in favor of this single generic tool, per the feature's Scope
section) -- ``set_classification`` is the sole classification-change entry
point for every domain.

An existing-but-broken document (feat-170-update-edit-parse-failure,
GitHub issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- case 4 of
the DEC 519d1206-4d2a-4500-9046-6db635209996 non-raising, structured-result
workaround chain): on a target ``id`` whose only matching on-disk file
fails to parse, every adapter now returns the non-raising
:class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
(``error``/``path``/``id``) instead of raising the domain's own
``XNotFoundError`` -- the adapter catches the ``load_by_id`` failure
(inside the domain lock, before any write), probes the domain's existing
parse-failure lookup (:func:`general.tools._doc_paths.find_parse_failure`,
called with the domain's own cache-backed ``read_<d>`` as ``read_fn``;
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
unchanged.

Safety (mirroring ``set_status``'s/``update``'s/``delete``'s own REQ-009/
REQ-003): the public :func:`set_classification` validates ``id`` via
``_path_safety.validate_id`` before dispatch (a ``ValueError`` before any
filesystem access), and every adapter confines the resolved path to the
domain's own base directory with ``_path_safety.assert_within`` after
``load_by_id``, inside the domain lock.

Since feat-27-validation added ``wrap_tool_errors``/``FRONTMATTER_CHANNEL``
(``models/md/_errors.py``) and already applies it to every ``set_status.py``
adapter around its ``XFrontmatter(**fm_data)`` reconstruction call, every
adapter here wraps its own reconstruction the same way (``domain="<d>"``,
``tool="set_classification"``, ``channel=FRONTMATTER_CHANNEL``) -- per the
feature's own Design Notes, skipping this would regress this tool's errors
to a pre-feat-27 bare/unhelpful shape while every sibling tool has the
enriched (field path + line reference + fix hint) shape.

## Functions

### `_set_classification_dec(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'DecFrontmatter | ParseFailureResult'`

Replace the classification of the decision identified by ``id_``.

See :func:`_set_classification_req` for the full semantics (same
``dec_lock``, ``load_by_id``, ``write_dec_file``, ``DecNotFoundError``).

**Language variants (feat-197-i18n Phase 120, DEC 38efdb66 item 2).**
``language`` (the caller's already-guarded value; default ``"en"``,
byte-identical to the pre-i18n adapter) selects the variant file: the
id is scanned for in ``dec_base_dir(language)``, the lock is the
variant's own (``dec_lock(dec_lock_key(id_, language))``), and only that one file is
written -- the EN document (bytes, ``updated``, cache entry) stays
untouched.


### `_set_classification_feat(id_: 'str', classification: 'str') -> 'FeatFrontmatter | ParseFailureResult'`

Replace the classification of the feature identified by ``id_``.

Mirrors :func:`_set_classification_dec`'s shape (same ``feat_lock``,
``load_by_id``, ``write_feat_file``, ``FeatNotFoundError``) -- see
:func:`_set_classification_req` for the full semantics -- with the same
feat-only divergence ``_update_feat``/``_set_status_feat`` document:
``id_`` resolves via ``feat.tools._paths``'s bespoke folder-per-document
shortcut, not a file-per-document directory scan. ``updated`` is bumped to the
same shared date+time timestamp as every other domain.


### `_set_classification_gol(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'GolFrontmatter | ParseFailureResult'`

Replace the classification of the goal identified by ``id_``.

See :func:`_set_classification_req` for the full semantics (same
``gol_lock``, ``load_by_id``, ``write_gol_file``, ``GolNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``gol_base_dir(language)``, the lock is the
variant's own (``gol_lock(gol_lock_key(id_, language))``), and only that one file is written --
the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
call.


### `_set_classification_prb(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'PrbFrontmatter | ParseFailureResult'`

Replace the classification of the problem statement identified by ``id_``.

See :func:`_set_classification_req` for the full semantics (same
``prb_lock``, ``load_by_id``, ``write_prb_file``, ``PrbNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``prb_base_dir(language)``, the lock is the
variant's own (``prb_lock(prb_lock_key(id_, language))``), and only that one file is written --
the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
call.


### `_set_classification_qa(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'QaFrontmatter | ParseFailureResult'`

Replace the classification of the QA document identified by ``id_``.

See :func:`_set_classification_req` for the full semantics (same
``qa_lock``, ``load_by_id``, ``write_qa_file``, ``QaNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``qa_base_dir(language)``, the lock is the
variant's own (``qa_lock(qa_lock_key(id_, language))``), and only that one file is written --
the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
call.


### `_set_classification_req(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'ReqFrontmatter | ParseFailureResult'`

Replace the classification of the requirement identified by ``id_``.

Shaped exactly like :func:`~.set_status._set_status_req` (same
``req_lock``, ``load_by_id``, raw-body re-read via the established
``frontmatter.loads(...).content`` mechanism and verbatim
re-persistence, frontmatter reconstructed through :class:`ReqFrontmatter`'s
own constructor, ``write_req_file``, ``ReqNotFoundError``), replacing
``classification`` instead of ``status``. Failure return (see the module
docstring): a target ``id`` whose only matching on-disk file fails to
parse yields the non-raising ``ParseFailureResult`` instead of
``ReqNotFoundError`` (a truly-absent id still raises).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``req_base_dir(language)``, the lock is the
variant's own (``req_lock(req_lock_key(id_, language))``), and only that one file is written --
the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
call.


### `_set_classification_rsk(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'RskFrontmatter | ParseFailureResult'`

Replace the classification of the risk identified by ``id_``.

See :func:`_set_classification_req` for the full semantics (same
``rsk_lock``, ``load_by_id``, ``write_rsk_file``, ``RskNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``rsk_base_dir(language)``, the lock is the
variant's own (``rsk_lock(rsk_lock_key(id_, language))``), and only that one file is written --
the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
call.


### `_set_classification_set(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'SetFrontmatter | ParseFailureResult'`

Replace the classification of the set document identified by ``id_``.

Mirrors :func:`_set_classification_sysrs`'s shape (same ``set_lock``,
``load_by_id``, ``write_set_file``, ``SetNotFoundError``; ``set`` is
dispatch-only from day one per DEC 36905d5b, so this adapter was
written directly in this shape) -- see :func:`_set_classification_req`
for the full semantics.

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``set_base_dir(language)``, the lock is the
variant's own (``set_lock(set_lock_key(id_, language))``), and only that one file is written
-- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
``language`` call.


### `_set_classification_sop(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'SopFrontmatter | ParseFailureResult'`

Replace the classification of the SOP identified by ``id_``.

Verbatim-shape port of :func:`_set_classification_dec` (same
``sop_lock``, ``load_by_id``, ``write_sop_file``, ``SopNotFoundError``;
``sop`` is the first domain built dispatch-only from day one per DEC
36905d5b, so this adapter was written directly in this shape) -- see
:func:`_set_classification_req` for the full semantics.

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``sop_base_dir(language)``, the lock is the
variant's own (``sop_lock(sop_lock_key(id_, language))``), and only that one file is written --
the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
call.


### `_set_classification_svg(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'SvgFrontmatter | ParseFailureResult'`

Replace the classification of the ``svg`` document identified by ``id_`` (feat-275-svg Task 140.110).

The shape of :func:`_set_classification_set` (same lock, ``load_by_id``,
``ParseFailureResult`` channel and cache warming; see :func:`_set_classification_req` for the
full semantics), with the block-only rewrite of :func:`~.set_status._set_status_svg`: the
stored file is split into its block and its body, the unchanged body is composed with the new
frontmatter in the canonical block, the complete text is validated in full
(``svg.tools._write.recompose_stored``, REQ-005), and only then is the file replaced
atomically. The body stays byte-identical (ACC-011). The public :func:`set_classification`
has already rejected a value that cannot be written as XML (``]]>``, or a character XML 1.0
does not allow) or that makes the block too large before any file access (REQ-015); the
block size of the exact new frontmatter is checked again before the rewrite (Task 250.110,
a ``ValueError``). A blank value clears the field, as for every domain.

**Language variants (feat-197-i18n, REQ-019).** ``language`` (the caller's already-guarded
value; default ``"en"``) selects the variant file: the id is scanned for in
``svg_base_dir(language)``, the lock is the variant's own, and only that one file is written.


### `_set_classification_sysrs(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'SysrsFrontmatter | ParseFailureResult'`

Replace the classification of the System Requirements Specification identified by ``id_``.

Mirrors :func:`_set_classification_sop`'s shape (same ``sysrs_lock``,
``load_by_id``, ``write_sysrs_file``, ``SysrsNotFoundError``; ``sysrs``
is dispatch-only from day one per DEC 36905d5b, so this adapter was
written directly in this shape) -- see :func:`_set_classification_req`
for the full semantics.

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``sysrs_base_dir(language)``, the lock is the
variant's own (``sysrs_lock(sysrs_lock_key(id_, language))``), and only that one file is written
-- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
``language`` call.


### `_set_classification_tsk(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'TskFrontmatter | ParseFailureResult'`

Replace the classification of the task list identified by ``id_``.

See :func:`_set_classification_req` for the full semantics (same
``tsk_lock``, ``load_by_id``, ``write_tsk_file``, ``TskNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``tsk_base_dir(language)``, the lock is the
variant's own (``tsk_lock(tsk_lock_key(id_, language))``), and only that one file is written --
the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
call.


### `_set_classification_txt(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'TxtFrontmatter | ParseFailureResult'`

Replace the classification of the free-form text document identified by ``id_``.

Mirrors :func:`_set_classification_sysrs`'s shape (same ``txt_lock``,
``load_by_id``, ``write_txt_file``, ``TxtNotFoundError``; ``txt`` is
dispatch-only from day one per DEC 36905d5b, so this adapter was
written directly in this shape) -- see :func:`_set_classification_req`
for the full semantics.

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``txt_base_dir(language)``, the lock is the
variant's own (``txt_lock(txt_lock_key(id_, language))``), and only that one file is written
-- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
``language`` call.


### `_set_classification_uc(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'UcFrontmatter | ParseFailureResult'`

Replace the classification of the use case identified by ``id_``.

See :func:`_set_classification_req` for the full semantics (same
``uc_lock``, ``load_by_id``, ``write_uc_file``, ``UcNotFoundError``).

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``uc_base_dir(language)``, the lock is the
variant's own (``uc_lock(uc_lock_key(id_, language))``), and only that one file is written --
the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
call.


### `_set_classification_vcr(id_: 'str', classification: 'str', language: 'str' = 'en') -> 'VcrFrontmatter | ParseFailureResult'`

Replace the classification of the verification case record identified by ``id_``.

Mirrors :func:`_set_classification_dec`'s shape (same ``vcr_lock``,
``load_by_id``, ``write_vcr_file``, ``VcrNotFoundError``) -- see
:func:`_set_classification_req` for the full semantics.

**Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
selects the variant file: the id is scanned for in ``vcr_base_dir(language)``, the lock is the
variant's own (``vcr_lock(vcr_lock_key(id_, language))``), and only that one file is written --
the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
call.


### `set_classification(id: 'str', type: 'WholeBodyType', classification: 'str', language: 'str' = 'en') -> '_SetClassificationFrontmatter'`

Replace the ``classification`` frontmatter field of an existing document.

Cross-domain generic for the whole-body document types
(``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``);
dispatches on ``type`` to the domain's own adapter (same lock, same id
resolution, same body handling, same domain not-found error).

The existing file's frontmatter is carried over with every field
preserved except ``classification`` (replaced) and ``updated`` (bumped
to the current date+time timestamp, via
``general.tools._timestamps.now_timestamp()``); the body is never
touched -- its raw, on-disk markdown (not a render of the parsed
model) is re-read and re-persisted verbatim.

``classification`` is fully free-text: the domain's shared
``MarkdownFrontmatter`` base normalizes a blank/whitespace-only value to
``None`` (feat-56-classification Phase 1) when the frontmatter is
reconstructed through the domain's own ``XFrontmatter`` constructor, so
passing ``""`` or whitespace here clears the field back to
``None``/absent in the rendered YAML.

Safety (mirroring ``set_status``'s/``update``'s/``delete``'s own
REQ-009/REQ-003): ``id`` is validated via ``_path_safety.validate_id``
(no ``/``, no ``\``, no ``..``, plus the dispatched domain's own
    format -- canonical lowercase-hex UUID for every domain other than
    ``feat``, ``feat-NNN-slug`` for ``feat``) **before** any filesystem access, so a
path-injection attempt, a wrong-format id, or an unknown ``type``
is a ``ValueError`` raised before dispatch. Each adapter additionally
confines the resolved path to the domain's own base directory with
``_path_safety.assert_within`` inside the lock -- defense-in-depth
against any future gap in the id validation.

Parameters
----------
id:
    The document's specmgr-assigned identifier.
type:
    The document type / domain: one of ``req``, ``uc``, ``tsk``,
    ``qa``, ``prb``, ``gol``, ``rsk``, ``dec``, ``sop``, ``feat``,
    ``vcr``, ``sysrs``, ``txt``, ``set``, ``svg``.
classification:
    The new classification value. Fully free-text; a blank or
    whitespace-only value clears the field back to ``None``/absent.
    For ``svg`` it must be writable as XML: no ``]]>`` and no character
    XML 1.0 does not allow; and the specmgr block it makes must not
    exceed 64 KiB.
language:
    The language variant to act on (feat-197-i18n Phase 120, DEC
    38efdb66 items 1/2/6): ``"en"`` (the default, same as omitting
    it) acts on the document of the default language (``en``), in the
    ``docs/<type>/en/<shard>/`` directory; any other ISO 639-1-shaped lowercase two-letter code
    (e.g. ``"de"``) acts on that language's variant, located by
    id-scan of ``docs/<type>/{language}/`` (the variant's basename is
    never re-derived); only that one file is touched: the EN
    document's bytes, ``updated`` timestamp, and cache entry stay
    untouched. Shape-guarded before any filesystem access (like
    ``id``). Every whole-body ``type`` except ``feat`` supports a non-default language
    (``feat`` is always English: a non-default language for it raises a
    ``ValueError``).

Returns
-------
ReqFrontmatter | UcFrontmatter | TskFrontmatter | QaFrontmatter | PrbFrontmatter |
GolFrontmatter | RskFrontmatter | DecFrontmatter | FeatFrontmatter | SopFrontmatter |
VcrFrontmatter | SysrsFrontmatter | TxtFrontmatter | SetFrontmatter | SvgFrontmatter |
ParseFailureResult
    On success, the updated document's frontmatter only (no body) of the
    dispatched domain type; use the corresponding ``get_<d>`` tool to
    fetch the full document afterward. On a target ``id`` whose only
    matching on-disk file fails to parse, a non-raising
    :class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
    (``error``/``path``/``id``) instead of the domain's not-found error
    -- ``error`` is byte-identical to the domain's ``list_<d>`` failed
    row's ``error`` for the same file (identical field path and cause,
    including the trailing pydantic documentation line; DEC
    9080b37c-82b3-4f63-81f1-79641d0bf14c) (feat-170-update-edit-parse-
    failure, GitHub issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f
    -- case 4 of the DEC 519d1206-4d2a-4500-9046-6db635209996
    non-raising, structured-result workaround chain).

Raises
------
ValueError
    ``id`` is a path-injection attempt or not in the dispatched
    domain's own format, or ``type`` is an unknown document type
    (raised before any filesystem access; nothing is written). Also
    raised, before any filesystem access, for a malformed ``language``
    (not an ISO 639-1-shaped lowercase two-letter code), a non-default
    ``language`` with ``type`` ``feat`` (always English), or a non-default
    ``language`` without a packaged heading-mapping table, and for
    ``type`` ``svg`` a ``classification`` containing ``]]>`` or a
    character XML 1.0 does not allow, or one that makes the specmgr
    block exceed 64 KiB (also checked with the exact new frontmatter
    after the lookup, before the file is read for the rewrite; nothing
    is written).
ReqNotFoundError / UcNotFoundError / TskNotFoundError / QaNotFoundError /
PrbNotFoundError / GolNotFoundError / RskNotFoundError / DecNotFoundError /
FeatNotFoundError / SopNotFoundError / VcrNotFoundError / SysrsNotFoundError /
TxtNotFoundError / SetNotFoundError / SvgNotFoundError
    The target id is truly absent (no file on disk matches it at all) --
    the domain's own not-found error, unchanged from the sibling generic
    tools. An existing-but-broken document returns the non-raising
    ``ParseFailureResult`` instead (see Returns).

