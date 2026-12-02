#!/usr/bin/env bash
# feat-275-svg, Task 050.100 -- list the SVG tools the spike can use on this host
#
# Host:    the developer machine (nxt).
# Who:     agent or owner.
# Effect:  Read-only. Looks for the tools that write or rewrite SVG files (editors, optimizers, XML tools) on PATH and
#          as local Docker images. Installs nothing and pulls nothing.
#          Writes bin/results/050-100-tool-inventory-<UTC>.log.
# Usage:   bin/050-100-00-tool-inventory.sh
# Env:     INKSCAPE_IMAGE (optional; a local Docker image that has the `inkscape` command)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
NOW="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "${HERE}/results"
exec > >(tee "${HERE}/results/050-100-tool-inventory-${NOW}.log") 2>&1
echo "feat-275-svg spike, Task 050.100 tool-inventory ${NOW}"
echo "python3   $(python3 --version 2>&1)"
for tool in inkscape drawio draw.io xmllint scour svgo mmdc plantuml rsvg-convert uvx npx docker; do
  path="$(command -v "${tool}" || true)"
  printf '%-13s %s\n' "${tool}" "${path:-not installed}"
done
if command -v docker >/dev/null; then
  echo "--- local Docker images that match plantuml|mermaid|drawio|inkscape|kroki"
  docker images --format '{{.Repository}}:{{.Tag}}' | grep -iE 'plantuml|mermaid|drawio|inkscape|kroki' || echo "none"
fi
echo "INKSCAPE_IMAGE=${INKSCAPE_IMAGE:-not set}"
echo "RESULT: INFO"
