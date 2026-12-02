---
description: Adopt an SVG file as a specmgr svg document (or import it again for an existing one) -- $1 is the path of the .svg file.
---

Adopt an SVG file. My input:

- `$1` (required): the path of the `.svg` file. If it is missing, ask me for
  it with the `question` tool rather than guessing.

1. Load the `specmgr-svg` skill and follow its adopt flow for `$1` exactly
   as written there.
2. Report what the skill's flow says to report. Do not commit.
