# SVG fixture corpus

The files in this folder are the benign corpus of the `svg` domain tests (feat-275-svg, ACC-002 and ACC-006). Every file must be accepted by the security profile, and the two write properties (P1, P2) must hold for every file. The tests read the files as bytes and decode them as UTF-8, so the line endings and the byte order mark of a file are kept as they are. Do not reformat a file and do not add a final line break.

## Real exports

The files in `structurizr-c4plantuml/`, `structurizr-plantuml/` and `plantuml/` are real tool exports. They were generated once, on 2026-11-28, during the spike of feat-275-svg (Task 050.125) and copied here unchanged. No file has a root `title`, a specmgr block, a DOCTYPE, a byte order mark or CRLF line endings; that is how the tools write them.

Tool versions:

- Structurizr 2026.10.26 (Docker image `structurizr/structurizr:2026.10.26-noble`)
- PlantUML 1.2026.6 / 6287b33 (Docker image `plantuml/plantuml:latest` of that date)

Both containers ran from local images with `--network none`.

How they were generated:

1. Structurizr exported one C4 workspace (a system context, a container, a component and a dynamic view) to PlantUML sources in two dialects: `structurizr export -w workspace.dsl -f plantuml/c4plantuml` and `-f plantuml/structurizr`.
2. PlantUML rendered each source to SVG in pipe mode: `plantuml -tsvg -pipe < source.puml > source.svg`.

| Folder | Source | Files |
| --- | --- | --- |
| `structurizr-c4plantuml/` | Structurizr export, C4-PlantUML dialect, rendered by PlantUML | 4 |
| `structurizr-plantuml/` | Structurizr export, Structurizr-PlantUML dialect, rendered by PlantUML (each view and its key) | 8 |
| `plantuml/` | hand-written PlantUML sources (activity, class, component, sequence, state, use case, C4 by hand, links with tooltips), rendered by PlantUML | 8 |

To regenerate, run the same two steps with the same images and replace the files. A newer tool version changes the files; the tests do not depend on their exact content.

## Input forms

The files in `forms/` are hand-written, one per accepted input form: a plain file, a file without a root `title`, a byte order mark, CRLF line endings, an XML declaration, a comment before the root, one single line, `>` inside an attribute value, a root `desc` without a `title`, a root `title` that is not the first child, a root `title` with escaped markup (`&lt;`; a `title` or `desc` holds text only, so the earlier form with child markup and a comment, `title-with-markup.svg`, is an attack sample since feat-275-svg Task 220.100), a nested `title` only, CSS with `url(#fragment)`, a link and a `use`, an embedded PNG, and editor data in other namespaces (Inkscape style).

## Attack samples

The attack samples are in the sibling folder `../attacks/`, one attack per file. Every one of them must be rejected. They are hand-written and harmless: every URL points to the reserved domain `evil.example`.
