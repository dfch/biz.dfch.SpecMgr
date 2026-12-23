# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""``version`` -- print the installed ``biz-dfch-specmgr`` version."""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as installed_version

import typer


def version() -> None:
    """Print the installed ``biz-dfch-specmgr`` version."""
    try:
        typer.echo(installed_version("biz-dfch-specmgr"))
    except PackageNotFoundError:
        typer.echo("unknown (package not installed)")
