# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Entry point for ``python -m biz.dfch.specmgr``.

Requires the ``cli`` extra (``pip install biz-dfch-specmgr[cli]``).
"""

from .cli import app

if __name__ == "__main__":
    app()
