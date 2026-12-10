# `biz.dfch.specmgr.general.tools.validate`

``@mcp.tool()`` wrapper: validate (feat-81-83-validation, Phase 2).

The generic, cross-domain, type-dispatched dry-run validation tool for the
whole-body document types
(``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/
``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``). It dispatches on the explicit ``type``
parameter to a private per-domain adapter (``_validate_<d>``), each a
verbatim port of the deleted ``validate_<d>`` tool's body: ``has_frontmatter``
detection via ``bool(frontmatter.loads(content).metadata)``, then either
``<Model>.from_text(format_text(content))`` (``full=False``, body-only path)
or ``parse_<d>(content)`` (``full=True``, full-document path), wrapped in
``wrap_tool_errors(domain=..., tool="validate", channel=...)`` for message
enrichment (feat-27-validation) -- same as every deleted per-domain tool,
except the generic tool's own name (``"validate"``) is now the ``tool=``
label, mirroring ``update``'s/``set_status``'s own generic-tool-name
convention rather than the retired per-domain tool name.

Unlike ``update``/``set_status``/``set_classification``/``delete``,
``validate`` is disk-free and id-free (a content-based dry run) for
every one of the whole-body domains -- no lock, no filesystem access, no
id resolution is needed, exactly like every one of today's per-domain
``validate_<d>`` tools already was.

**Non-raising contract (REQ-004)**: unlike every other generic tool in this
package, ``validate`` never raises for a content-validation failure. The
public :func:`validate` wraps each adapter call in
``try``/``except (AssertionError, pydantic.ValidationError, yaml.YAMLError)``
and turns a caught exception into
``{"valid": False, "errors": [{"message": str(exception)}]}`` instead of
letting it propagate -- reusing feat-27-validation's already-enriched
message as the sole error entry's ``message``, capped at
``_MAX_VALIDATE_ERROR_CHARS`` characters via
``models/md/_markdown.py::snippet()`` (issue #110): a structurally
malformed document can produce a message several hundred characters long
once ``wrap_tool_errors``'s domain/tool/channel label is prepended, so the
message is truncated (with a trailing ``"... (truncated)"`` suffix) rather
than returned verbatim without limit. A ``full``/
content-shape mismatch (``full=True`` with body-only content, or
``full=False`` with a complete document) is a caller-usage error, not a
content-validation failure, and is **not** in that catch set: it is a bare
``ValueError`` raised by the adapter itself, before the wrapped parse call
ever runs, and it still propagates through :func:`validate` unchanged, same
as it always did through the retired per-domain tools (``svg`` has no shape
check: both shapes are complete SVG files, see ``_validate_svg``). An unsupported
``type`` is likewise a ``ValueError``, raised before any adapter runs at
all. See DEC 078bf395-0a5f-4afd-84f6-b7a2191a00e6, which extends DEC
36905d5b-8057-4294-8665-c7eed5534db0's dispatch-only convention
(previously covering only mutation-adjacent tools) to this read-only/
dry-run tool category.

The parameter is intentionally named ``type`` (it matches the frontmatter
field vocabulary the client already knows); no enabled ruff rule objects
to the builtin shadow.

## Functions

### `_detect_frontmatter(content: 'str', *, domain: 'str') -> 'bool'`

Return whether ``content`` carries a non-empty YAML frontmatter block (REQ-010).

Every adapter below used to probe this via a raw, unwrapped
``bool(frontmatter.loads(content).metadata)`` call, run before ``full`` was even branched
on and entirely outside any error-enrichment context. For malformed frontmatter YAML, that
raised PyYAML's own opaque error (``"<unicode string>"`` location name, block-relative line
number) instead of ``parse_<d>``'s enriched form (``"the frontmatter block"`` naming,
document-relative line number). This helper composes the same two enrichment layers
``parse_<d>``'s own pipeline does, in the same order:
:func:`~biz.dfch.specmgr.models.md._frontmatter_parse.enrich_frontmatter_yaml_error`
(block-naming + document-relative line remap) first/innermost -- mirroring
``models/md/_frontmatter_parse.py::parse_frontmatter``'s own
``except yaml.YAMLError: raise enrich_frontmatter_yaml_error(...) from error`` -- then
:func:`~biz.dfch.specmgr.models.md._errors.wrap_tool_errors`'s own domain/tool labeling
second/outermost, exactly like every ``parse_<d>`` tool wrapper's own
``with wrap_tool_errors(domain=..., tool="parse_<d>"): ...``. The net effect: a
malformed-YAML ``validate(type=<domain>, content=..., full=True)`` call's error message is
textually identical to ``parse_<domain>``'s own message for byte-identical input, modulo the
``tool=`` label itself (``"validate"`` here vs. ``"parse_<domain>"`` there).

Kept as a private helper local to this module, not promoted to a shared ``models/md``
module, per an explicit Phase 6 scoping decision (feat-81-83-validation) -- nothing else in
the codebase currently needs this exact composition.

Parameters
----------
content:
    The candidate document content to probe for a frontmatter block.
domain:
    The short domain code (e.g. ``"req"``, ``"dec"``) to name in the enriched message on a
    malformed-YAML failure -- the same ``domain`` value the calling adapter already passes
    to its own ``wrap_tool_errors`` calls.

Returns
-------
bool
    ``True`` if ``content`` carries a non-empty YAML frontmatter block, ``False`` otherwise.

Raises
------
yaml.YAMLError
    Malformed frontmatter YAML -- enriched exactly like ``parse_<domain>``'s own message
    (frontmatter-block naming, document-relative line number), with this call's own
    ``"{domain} validate"`` tool-boundary label prepended on top.


### `_validate_dec(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as decision markdown -- verbatim port of the retired ``validate_dec``.

See :func:`_validate_req` for the shared semantics.


### `_validate_feat(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as feature markdown -- verbatim port of the retired ``validate_feat``.

See :func:`_validate_req` for the shared semantics. Note that
``full=True`` does **not** check the "frontmatter ``id`` equals
containing folder's name" invariant -- that is enforced at the
addressing/tool layer (``feat.tools._paths``), not here, since this
disk-free tool has no path/folder-name to check against.


### `_validate_gol(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as goal markdown -- verbatim port of the retired ``validate_gol``.

See :func:`_validate_req` for the shared semantics.


### `_validate_prb(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as problem statement markdown -- verbatim port of the retired ``validate_prb``.

See :func:`_validate_req` for the shared semantics.


### `_validate_qa(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as QA markdown -- verbatim port of the retired ``validate_qa``.

See :func:`_validate_req` for the shared semantics.


### `_validate_req(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as requirement markdown -- verbatim port of the retired ``validate_req``.

See the module docstring for the shared ``has_frontmatter``/``full``
semantics every adapter in this module follows.


### `_validate_rsk(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as risk markdown -- verbatim port of the retired ``validate_rsk``.

See :func:`_validate_req` for the shared semantics.


### `_validate_set(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as set markdown.

Verbatim-shape port of :func:`_validate_sysrs` (same ``set`` domain
label, ``parse_set`` for the full document, ``parse_set_body`` -- the
single body-validation entry point the write adapters share -- for the
body-only shape; ``set`` is dispatch-only from day one per DEC
36905d5b) -- see :func:`_validate_req` for the shared semantics.


### `_validate_sop(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as SOP markdown -- verbatim port of the retired ``validate_sop``.

See :func:`_validate_req` for the shared semantics.


### `_validate_svg(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as an ``svg`` body or a complete stored ``svg`` file (feat-275-svg Task 130.120, REQ-015).

Unlike every markdown adapter, there is no ``full``/content-shape check: a body and a stored
file are both complete XML files, so the shape cannot tell them apart (Design Notes
"Validate semantics"). ``full=False`` checks a body: one specmgr block in the text is removed
without reading it, then everything REQ-008 to REQ-010 require (the input form, the security
profile, a non-empty root ``title``) -- exactly what ``create_svg`` accepts without a ``title``
parameter. ``full=True`` checks a complete stored file: the same plus exactly one valid block;
a missing block is a content failure (``valid=False``) whose message points at ``adopt_svg``
(REQ-016), never a ``ValueError``.


### `_validate_sysrs(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as System Requirements Specification markdown.

Verbatim port of the retired ``validate_sysrs`` -- see
:func:`_validate_req` for the shared semantics.


### `_validate_tsk(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as task list markdown -- verbatim port of the retired ``validate_tsk``.

See :func:`_validate_req` for the shared semantics.


### `_validate_txt(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as free-form text markdown.

Verbatim-shape port of :func:`_validate_sysrs` (same ``txt`` domain
label, ``parse_txt`` for the full document, ``parse_txt_body`` -- the
single body-validation entry point the write adapters share -- for the
body-only shape; ``txt`` is dispatch-only from day one per DEC
36905d5b) -- see :func:`_validate_req` for the shared semantics.


### `_validate_uc(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as use case markdown -- verbatim port of the retired ``validate_uc``.

See :func:`_validate_req` for the shared semantics.


### `_validate_vcr(content: 'str', full: 'bool') -> 'None'`

Validate ``content`` as verification case record markdown -- verbatim port of the retired ``validate_vcr``.

See :func:`_validate_req` for the shared semantics.


### `validate(type: 'WholeBodyType', content: 'str', full: 'bool' = False) -> 'ValidateResult'`

Validate ``content`` as markdown of the given document ``type``, without reading or writing any file.

Cross-domain generic for every whole-body document type
(``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/
``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``); dispatches on ``type`` to the domain's own
private adapter (same ``has_frontmatter`` detection, same
``full=True``/``full=False`` body-only-vs-complete-document semantics,
same ``wrap_tool_errors`` message enrichment as every retired
per-domain ``validate_<d>`` tool). "Validate" means letting the
domain's own Pydantic model/document validators run during parsing --
there is no separate validation pass; successfully constructing the
model *is* the validation.

Unlike every other generic tool in ``general.tools``, ``validate``
never raises for a content-validation failure (REQ-004): a caught
``AssertionError``, ``pydantic.ValidationError``, or ``yaml.YAMLError``
(``full=True`` only, malformed frontmatter YAML) is turned into
``ValidateResult(valid=False, errors=[ValidationErrorEntry(message=...)])``
instead of propagating -- reusing feat-27-validation's already-enriched
message (field path, line reference, cause/fix hint, plus this tool's
own domain/``validate``/channel prefix) as the sole error entry's
``message``, but capped at ``_MAX_VALIDATE_ERROR_CHARS`` characters via
:func:`~biz.dfch.specmgr.models.md._markdown.snippet` (issue #110):
``str(exception)`` is passed through
``snippet(str(exception), max_chars=_MAX_VALIDATE_ERROR_CHARS)`` rather
than embedded verbatim without limit, so a structurally malformed
document can no longer produce an unbounded message.

A ``full``/content-shape mismatch is a caller-usage error, not a
content-validation failure, and is **not** caught: ``content`` must be
body markdown only when ``full=False`` (the shape ``create_<d>`` and
the generic ``update`` tool accept), or a complete document
(frontmatter and body together) when ``full=True`` -- passing the
wrong shape raises ``ValueError`` before the domain's own parse/
validation logic ever runs. An unsupported ``type`` is likewise a
``ValueError``, raised before any adapter is dispatched.

``svg`` (feat-275-svg Task 130.120, REQ-015) has no shape check, because
a body and a stored file are both complete XML files: ``full=False``
validates a body (one specmgr block in it is removed without reading it,
then the input form, the security profile and a non-empty root
``title`` are checked -- the content ``update`` and ``create_svg``
without a ``title`` parameter accept), and ``full=True`` validates a
complete stored file (the same plus exactly one valid block). Neither
value of ``full`` raises ``ValueError`` for ``svg``: a missing block
under ``full=True`` is ``valid=False`` with the ``adopt_svg`` pointer.

Parameters
----------
type:
    The document type / domain: one of ``req``, ``uc``, ``tsk``,
    ``qa``, ``prb``, ``gol``, ``rsk``, ``dec``, ``sop``, ``feat``,
    ``vcr``, ``sysrs``, ``txt``, ``set``, ``svg``.
content:
    The markdown (for ``svg``: the SVG text) to validate.
full:
    ``False`` (default): ``content`` must be body markdown only
    (``svg``: a body, see above).
    ``True``: ``content`` must be a complete document (frontmatter and
    body together; ``svg``: a stored file with its specmgr block).

Returns
-------
ValidateResult
    ``{valid: True, errors: []}`` on success;
    ``{valid: False, errors: [{message: "..."}]}`` on a caught
    content-validation failure.

Raises
------
ValueError
    ``type`` is not one of the supported domains, or ``full`` does not
    match whether ``content`` carries a frontmatter block (never for
    ``svg``).

