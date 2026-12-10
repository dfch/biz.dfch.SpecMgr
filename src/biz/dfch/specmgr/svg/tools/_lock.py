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

"""Per-document in-process lock guarding ``svg`` document mutations (feat-275-svg Phase 120).

A port of ``set.tools._lock`` unchanged except for naming: every write of an ``svg`` document
(``create_svg`` for a language variant, ``adopt_svg``, and later the generic tools' ``svg``
adapters) wraps its whole read-modify-write sequence in ``with svg_lock(svg_lock_key(id,
language)):``. ``adopt_svg`` needs no lock of its own: it takes the document lock of its target
``(id, language)`` like every write (Design Notes "Adopt").
"""

from __future__ import annotations

import threading
from collections.abc import Iterator
from contextlib import contextmanager

from ...general.tools._path_safety import DEFAULT_LANGUAGE

__all__ = ["svg_lock", "svg_lock_key"]

_registry_lock = threading.Lock()

_locks: dict[str, threading.Lock] = {}


def _lock_for(id_: str) -> threading.Lock:
    """Return the (lazily created) lock instance for ``id_``."""
    with _registry_lock:
        lock = _locks.get(id_)
        if lock is None:
            lock = threading.Lock()
            _locks[id_] = lock
        return lock


def svg_lock_key(id_: str, language: str | None = None) -> str:
    """Return the lock key for ``svg`` document ``id_`` in ``language``.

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
    """
    assert isinstance(id_, str), type(id_)
    assert language is None or isinstance(language, str), type(language)

    result = id_ if language is None or language == DEFAULT_LANGUAGE else f"{id_}/{language}"
    return result


@contextmanager
def svg_lock(id_: str) -> Iterator[None]:
    """Serialize the read-modify-write sequence for the ``svg`` document with lock key ``id_``.

    The argument is the lock key: the bare id for the default (EN) document, or
    :func:`svg_lock_key`'s per-language key for a language variant.
    """
    lock = _lock_for(id_)
    with lock:
        yield
