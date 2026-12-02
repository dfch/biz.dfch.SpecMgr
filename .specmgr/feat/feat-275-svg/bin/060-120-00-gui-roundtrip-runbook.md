# feat-275-svg, Task 060.120 -- open and save the embedded files in the editors (owner runbook)

**Optional since the owner decision of 2026-11-28:** the project generates its images with Structurizr and PlantUML (Task 050.125), and a file an editor damages is imported again with `adopt_svg`. Run this only to learn what another tool does.

**Who:** the owner (a person). An agent cannot do this task: it needs the editors' graphical "open" and "save".

**Why:** this is the one question eleven plan reviews could not answer: does an editor keep the element
`<metadata id="specmgr"><![CDATA[ ... ]]></metadata>` when a person opens the file, changes something and saves it?
The command-line rewriters of Task 060.110 are a stand-in; an editor's own save path can differ.

**Effect:** you save copies into `bin/corpus/user-roundtrip/<tool>/`. The directory is ignored by git. The source
files in `bin/work/embedded/` are not changed (save under a new name, do not overwrite).

## Steps

1. Run `bin/060-100-00-embed-block.py`. It writes the files with the block to `bin/work/embedded/`.

2. Pick these three files (they cover the single-line, the pretty-printed and the editor-style layout):

   - `bin/work/embedded/corpus-synthetic/plain.svg`
   - `bin/work/embedded/corpus-synthetic/single-line.svg`
   - `bin/work/embedded/corpus-synthetic/inkscape-style.svg`

   Add one of your own files from `bin/work/embedded/<your tool folder>/` when Task 050.130 is done.

3. For each editor you use, open each file, move one shape (so the editor has a reason to write), and save a copy
   under the same file name into the folder of that editor and save mode:

   | Folder                                              | Editor and save mode                              |
   |-----------------------------------------------------|---------------------------------------------------|
   | `bin/corpus/user-roundtrip/inkscape-gui-inkscape/`  | Inkscape, "Save As", type "Inkscape SVG"          |
   | `bin/corpus/user-roundtrip/inkscape-gui-plain/`     | Inkscape, "Save As", type "Plain SVG"             |
   | `bin/corpus/user-roundtrip/inkscape-gui-optimized/` | Inkscape, "Save As", type "Optimized SVG"         |
   | `bin/corpus/user-roundtrip/drawio-import-export/`   | draw.io, "File > Import", then "Export as > SVG"  |
   | `bin/corpus/user-roundtrip/illustrator/`            | Illustrator, "Save As > SVG"                      |
   | `bin/corpus/user-roundtrip/<other-tool>/`           | any other editor you use                          |

   draw.io does not edit a foreign SVG; it embeds it as an image. A lost block there is the expected result, and it
   is still a result the plan must state.

4. Classify and check:

   ```bash
   cd .specmgr/feat/feat-275-svg
   bin/060-130-00-classify-survival.py
   bin/070-110-00-roundtrip-property.py
   bin/090-100-00-summary.py
   ```

## How to read the result

`bin/060-130-00-classify-survival.py` prints one group per folder:

- `kept form=cdata yaml=identical first-child`: the editor keeps the block exactly. The strict REQ-003 would hold.
- `kept form=escaped ...`: the editor replaced the CDATA section by escaped text. The frontmatter is intact, but the
  current REQ-003 rejects the file. Reading the block by its XML meaning accepts it.
- `kept ... moved(depth N)`: the editor moved the block. REQ-004 already allows any position.
- `kept ... yaml=whitespace-changed`: the editor changed line breaks or indentation inside the block. YAML block
  style does not survive that; the plan must then write the frontmatter in a form that does (for example one
  attribute per field, or JSON on one line).
- `block-dropped`: the editor removed the element. After such a save the file is not adopted any more, and the plan
  must say what the user does then.

## Done when

At least the two Inkscape "Save As" folders hold the three files and the classify script has printed their groups.
