# `biz.dfch.specmgr.svg.tools._lock`

Per-document in-process lock guarding ``svg`` document mutations (feat-275-svg Phase 120).

A port of ``set.tools._lock`` unchanged except for naming: every write of an ``svg`` document
(``create_svg`` for a language variant, ``adopt_svg``, and later the generic tools' ``svg``
adapters) wraps its whole read-modify-write sequence in ``with svg_lock(svg_lock_key(id,
language)):``. ``adopt_svg`` needs no lock of its own: it takes the document lock of its target
``(id, language)`` like every write (Design Notes "Adopt").

## Functions

### `_lock_for(id_: 'str') -> 'threading.Lock'`

Return the (lazily created) lock instance for ``id_``.


### `svg_lock(id_: 'str') -> 'Iterator[None]'`

Serialize the read-modify-write sequence for the ``svg`` document with lock key ``id_``.

The argument is the lock key: the bare id for the default (EN) document, or
:func:`svg_lock_key`'s per-language key for a language variant.


### `svg_lock_key(id_: 'str', language: 'str | None' = None) -> 'str'`

Return the lock key for ``svg`` document ``id_`` in ``language``.

The bare ``id_`` for the default language (``None``/omitted or ``"en"``), and
``"<id_>/<language>"`` for any other language, so the language variants of one id are
serialized independently of each other (an id never contains ``/``: it is a validated UUID).

Parameters
----------
id_:
    The document id (shared by every language variant).
language:
    The variant's language; ``None``/omitted or ``"en"`` = the default (EN) document.

Returns
-------
str
    The key to pass to :func:`svg_lock`.

