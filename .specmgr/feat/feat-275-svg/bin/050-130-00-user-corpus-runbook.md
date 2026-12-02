# feat-275-svg, Task 050.130 -- supply real editor exports (owner runbook)

**Optional since the owner decision of 2026-11-28:** the project generates its images with Structurizr and PlantUML (Task 050.125), and a file an editor damages is imported again with `adopt_svg`. Run this only to learn what another tool does.

**Who:** the owner (a person). An agent cannot do this task: the editors are not installed on `nxt`.

**Why:** the synthetic files hold one input form each by construction, and the repository holds PlantUML output only.
The census (Task 070.100), the allowlist check (Task 080.110) and the round-trip check (Task 070.110) give a real
answer only for files that real tools wrote.

**Effect:** you copy files into `bin/corpus/user/`. The directory is ignored by git (`bin/.gitignore`), so a private
drawing is never committed. Nothing else changes.

## Steps

1. Export or copy one to three SVG files per tool that you use, and put them in a folder per tool:

   | Folder                         | What to put there                                                              |
   |--------------------------------|--------------------------------------------------------------------------------|
   | `bin/corpus/user/inkscape/`    | one file saved as "Inkscape SVG", one saved as "Plain SVG"                      |
   | `bin/corpus/user/drawio/`      | one export with formatted text (the default, uses `foreignObject`), one export with "Text Settings: Convert labels to SVG" or with formatted text switched off |
   | `bin/corpus/user/illustrator/` | one export with "Preserve Illustrator Editing Capabilities", one without        |
   | `bin/corpus/user/mermaid/`     | one flowchart, one sequence diagram                                            |
   | `bin/corpus/user/other/`       | Figma, Excalidraw, Graphviz, matplotlib, a browser "save as SVG", an icon set  |

2. Use files that you may show to an agent. The scripts print file names and element names, never file content.

3. Run the scripts again, in this order:

   ```bash
   cd .specmgr/feat/feat-275-svg
   bin/070-100-00-census.py
   bin/060-100-00-embed-block.py
   bin/060-110-00-roundtrip-rewriters.py
   bin/060-130-00-classify-survival.py
   bin/070-110-00-roundtrip-property.py
   bin/070-120-00-body-model-ops.py
   bin/080-110-00-check-allowlist.py
   bin/090-100-00-summary.py
   ```

## Done when

`bin/070-100-00-census.py` prints a `corpus-user` section with at least one file from Inkscape and one from draw.io.
