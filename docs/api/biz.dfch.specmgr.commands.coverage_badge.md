# `biz.dfch.specmgr.commands.coverage_badge`

``coverage-badge`` -- generate a static SVG coverage badge from .coverage data.

Reads the code coverage data file (.coverage) that pytest-cov writes during the test run,
extracts the total percentage, and renders a flat-style SVG badge suitable for
embedding in README and other documentation. The badge color is determined by
coverage threshold: ≥90% green, ≥75% yellowgreen, ≥50% yellow, else red.

Run this after ``uv run --frozen --all-extras pytest -n auto --cov=src --cov-report=`` (the command the
pre-commit hook runs) and commit the result.

## Functions

### `_color_for_coverage(percent: float) -> str`

Return a color name for the given coverage percentage.

Thresholds match shields.io's coverage badge scale:
- ≥90: green
- ≥75: yellowgreen
- ≥50: yellow
- <50: red


### `_get_coverage_percentage() -> float`

Read .coverage data and return the total percentage as a float (0-100).

Raises SystemExit if .coverage file does not exist.


### `_render_svg_badge(coverage_percent: float) -> str`

Render a flat-style SVG coverage badge.

Returns the full SVG string (XML), ready to write to a .svg file.
Badge shows label "coverage" and value "NN%" with color based on percentage.


### `coverage_badge(output: Annotated[pathlib.Path | None, <typer.models.OptionInfo object>] = None) -> None`

Generate coverage badge SVG from .coverage data.

Reads the code coverage data file (.coverage), computes the overall
percentage, and renders a flat-style SVG badge with color based on
coverage threshold. Write to ``docs/coverage.svg`` by default, or to
a custom path with ``--output``. Run this after
``uv run --frozen --all-extras pytest -n auto --cov=src --cov-report=`` (the command the
pre-commit hook runs) and commit the result.

