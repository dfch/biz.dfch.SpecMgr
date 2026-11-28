#!/usr/bin/env bash
# feat-275-svg, Task 050.120 -- collect real SVG files that already exist on this host
#
# Host:    the developer machine (nxt).
# Who:     agent or owner.
# Effect:  Copies every SVG file tracked in this repository to bin/work/corpus-local/repo/ and, when the local Docker
#          image plantuml/plantuml exists, renders three small diagrams to bin/work/corpus-local/plantuml-pipe/ (the
#          container runs with --network none). bin/work/ is ignored by git. Nothing outside bin/work/ and
#          bin/results/ is written. Writes bin/results/050-120-collect-local-corpus-<UTC>.log.
# Usage:   bin/050-120-00-collect-local-corpus.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(git -C "${HERE}" rev-parse --show-toplevel)"
OUT="${HERE}/work/corpus-local"
NOW="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "${HERE}/results" "${OUT}/repo" "${OUT}/plantuml-pipe"
exec > >(tee "${HERE}/results/050-120-collect-local-corpus-${NOW}.log") 2>&1
echo "feat-275-svg spike, Task 050.120 collect-local-corpus ${NOW}"
n=0
while IFS= read -r file; do
  cp "${REPO}/${file}" "${OUT}/repo/$(echo "${file}" | tr '/' '_')"
  n=$((n + 1))
done < <(git -C "${REPO}" ls-files '*.svg')
echo "repo: ${n} file(s) copied"
if command -v docker >/dev/null && docker image inspect plantuml/plantuml:latest >/dev/null 2>&1; then
  render() { printf '%s\n' "$2" | docker run --rm -i --network none plantuml/plantuml:latest -tsvg -pipe > "${OUT}/plantuml-pipe/$1.svg"; }
  render sequence $'@startuml\ntitle Buy Goods\nactor Customer\nCustomer -> Shop : order\nShop --> Customer : invoice\n@enduml'
  render usecase $'@startuml\nleft to right direction\nactor User\nrectangle System {\n  usecase "Store an SVG" as UC1\n}\nUser --> UC1\n@enduml'
  render component $'@startuml\ncomponent "REQ" {\n  [a] as A\n}\ncomponent "SVG" {\n  [b] as B\n}\nA --> B\n@enduml'
  echo "plantuml: $(ls "${OUT}/plantuml-pipe" | wc -l) file(s) rendered"
else
  echo "plantuml: skipped (no local image plantuml/plantuml:latest)"
fi
total="$(find "${OUT}" -name '*.svg' | wc -l)"
echo "total: ${total} file(s) in ${OUT#"${HERE}/"}"
[ "${total}" -gt 0 ] && echo "RESULT: PASS" || { echo "RESULT: FAIL no file collected"; exit 1; }
