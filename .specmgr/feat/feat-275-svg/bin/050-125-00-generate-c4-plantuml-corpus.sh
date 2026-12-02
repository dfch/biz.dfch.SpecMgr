#!/usr/bin/env bash
# feat-275-svg, Task 050.125 -- generate real SVG exports with Structurizr (C4) and PlantUML
#
# Host:    the developer machine (nxt). Needs the local Docker images structurizr/structurizr and plantuml/plantuml.
# Who:     agent or owner.
# Effect:  These are the two tool chains the project itself uses to produce SVG images, so their output is the
#          real-file corpus of the spike. Both containers run with --network none; nothing is pulled.
#          1. Structurizr exports bin/data/workspace.dsl to PlantUML sources in two dialects (C4-PlantUML and
#             Structurizr-PlantUML), to bin/work/generated-puml/.
#          2. PlantUML renders those sources and the hand-written sources of bin/data/puml/ to SVG, to
#             bin/work/corpus-generated/<c4plantuml|structurizr|plantuml>/.
#          bin/work/ is ignored by git. Nothing outside bin/work/ and bin/results/ is written.
#          Writes bin/results/050-125-generate-c4-plantuml-corpus-<UTC>.log.
# Usage:   bin/050-125-00-generate-c4-plantuml-corpus.sh
# Env:     DOCKER_USER_OPT (default empty, for rootless Docker), STRUCTURIZR_IMAGE (default structurizr/structurizr:2026.10.26-noble), PLANTUML_IMAGE (default
#          plantuml/plantuml:latest)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
STZ="${STRUCTURIZR_IMAGE:-structurizr/structurizr:2026.10.26-noble}"
PUML="${PLANTUML_IMAGE:-plantuml/plantuml:latest}"
GEN="${HERE}/work/generated-puml"
OUT="${HERE}/work/corpus-generated"
NOW="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "${HERE}/results"
exec > >(tee "${HERE}/results/050-125-generate-c4-plantuml-corpus-${NOW}.log") 2>&1
echo "feat-275-svg spike, Task 050.125 generate-c4-plantuml-corpus ${NOW}"
for image in "${STZ}" "${PUML}"; do
  docker image inspect "${image}" >/dev/null 2>&1 || { echo "RESULT: FAIL local Docker image ${image} is missing"; exit 1; }
done
echo "structurizr: $(docker run --rm --network none "${STZ}" version 2>&1 | grep -iE 'structurizr' | head -1)"
echo "plantuml:    $(docker run --rm --network none "${PUML}" -version 2>&1 | head -1)"
rm -rf "${GEN}" "${OUT}"
mkdir -p "${GEN}/c4plantuml" "${GEN}/structurizr" "${OUT}/c4plantuml" "${OUT}/structurizr" "${OUT}/plantuml"
cp "${HERE}/data/workspace.dsl" "${GEN}/workspace.dsl"
# Rootless Docker (this host): the container's root is the calling user, so no -u option; with a rootful
# daemon set DOCKER_USER_OPT="-u $(id -u):$(id -g)" to keep the output files owned by the caller.
# shellcheck disable=SC2206
RUN=(docker run --rm --network none ${DOCKER_USER_OPT:-} -e HOME=/tmp)

for dialect in c4plantuml structurizr; do
  "${RUN[@]}" -v "${GEN}:/w" "${STZ}" export -w /w/workspace.dsl -f "plantuml/${dialect}" -o "/w/${dialect}" \
    > "${GEN}/export-${dialect}.log" 2>&1 || true
  n="$(find "${GEN}/${dialect}" -name '*.puml' | wc -l)"
  echo "structurizr export plantuml/${dialect}: ${n} source(s)"
  if [ "${n}" -eq 0 ]; then
    grep -E 'ERROR|Exception' "${GEN}/export-${dialect}.log" | head -3 || true
    echo "RESULT: FAIL structurizr export ${dialect} wrote no source"
    exit 1
  fi
done

render() { # render <source dir> <output dir>; one container per file, source on stdin (pipe mode)
  local src
  for src in "$1"/*.puml; do
    docker run --rm -i --network none "${PUML}" -tsvg -pipe < "${src}" > "$2/$(basename "${src}" .puml).svg" \
      || echo "  render failed: $(basename "${src}")"
  done
}
render "${GEN}/c4plantuml" "${OUT}/c4plantuml"
render "${GEN}/structurizr" "${OUT}/structurizr"
render "${HERE}/data/puml" "${OUT}/plantuml"

fail=0
for dir in c4plantuml structurizr plantuml; do
  n="$(find "${OUT}/${dir}" -name '*.svg' | wc -l)"
  bad="$(grep -lE 'Cannot open URL|Syntax Error|cannot include' "${OUT}/${dir}"/*.svg 2>/dev/null | wc -l || true)"
  echo "${dir}: ${n} SVG file(s), ${bad} with a PlantUML error picture"
  [ "${n}" -gt 0 ] && [ "${bad}" -eq 0 ] || fail=1
done
total="$(find "${OUT}" -name '*.svg' | wc -l)"
[ "${fail}" -eq 0 ] && echo "RESULT: PASS ${total} files" || { echo "RESULT: FAIL an output is missing or is an error picture"; exit 1; }
