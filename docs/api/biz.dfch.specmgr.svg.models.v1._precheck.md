# `biz.dfch.specmgr.svg.models.v1._precheck`

The raw-text pre-check of an ``svg`` file or body (feat-275-svg Phase 100, REQ-009).

The pre-check works on the ``str`` (from a file read, or the content a tool receives) and runs
before any XML parsing. It removes the two classic XML attacks without a third-party package:
with no ``<!DOCTYPE`` and no ``<!ENTITY`` in the text there is no DTD, so no external entity can
be fetched and no entity can expand (only the five predefined entities exist).

What it checks, in this order:

1. The text can be encoded as UTF-8 (a lone surrogate cannot).
2. The encoded text is not larger than the body limit and the block limit together. The limits
   themselves are on the two parts and are checked once the parts are known
   (:func:`check_body_size`, and the block limit in ``_block``).
3. The text holds no ``<!DOCTYPE`` and no ``<!ENTITY`` (a plain scan of the whole text).
4. An XML declaration, when present, names no encoding other than UTF-8. A leading byte order
   mark (U+FEFF) is kept and accepted.

The sizes are measured as ``len(text.encode("utf-8"))``. The limits are module constants; there
is no environment variable for them.

## Functions

### `_check_encoding_declaration(text: 'str') -> 'None'`

Reject an XML declaration that names an encoding other than UTF-8.


### `check_body_size(size: 'int') -> 'None'`

Reject a body that is larger than :data:`MAX_BODY_BYTES`.

Parameters
----------
size:
    The size of the body (the text without the specmgr block) in UTF-8 bytes.

Raises
------
SvgPrecheckError
    ``size`` is larger than the limit.


### `check_raw_size(size: 'int', what: 'str' = 'the text') -> 'None'`

Reject a raw text (or file) larger than the body limit and the block limit together.

``adopt_svg`` calls it with the size of the source file from ``stat()`` before it reads the
file into memory (feat-275-svg Task 190.160); :func:`precheck` with the size of the text.

Parameters
----------
size:
    The size in bytes.
what:
    What is measured, named in the message (``"the text"`` or ``"the file"``).

Raises
------
SvgPrecheckError
    ``size`` is larger than :data:`MAX_BODY_BYTES` and :data:`MAX_BLOCK_BYTES` together.


### `precheck(text: 'str') -> 'bytes'`

Check the raw text of an ``svg`` file or body before any XML parsing.

Parameters
----------
text:
    The complete text, as read from a file or received by a tool.

Returns
-------
bytes
    The UTF-8 encoding of ``text``: the bytes every later step parses and slices.

Raises
------
SvgPrecheckError
    The text cannot be encoded as UTF-8, is larger than both limits together, holds a
    ``<!DOCTYPE`` or ``<!ENTITY``, or declares another encoding.

