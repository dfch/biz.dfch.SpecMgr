#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Thin launcher for the agent-test harness (feat-277).

`evals/` is development-only and deliberately not part of the wheel (the
folder name `agent-test` is not a legal Python identifier, so the
importable package lives one level down as `agent_test/`). This launcher
puts the harness root on `sys.path` and dispatches to
`agent_test.cli.main`:

    uv run --frozen python evals/agent-test/run.py --ref <commit> --skip-opencode
    uv run --frozen python evals/agent-test/run.py --ref <commit> --oc-host <ssh-host>
    uv run --frozen python evals/agent-test/run.py --ref <commit> --area dec --skip-opencode

The same package is importable by the unit tests under
`tests/evals/agent_test/` (whose `conftest.py` performs the identical
`sys.path` insertion).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent_test.cli import main  # noqa: E402 -- path setup must run first

if __name__ == "__main__":
    sys.exit(main())
