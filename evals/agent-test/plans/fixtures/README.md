# Fixtures of the agent-test plans

A run copies this directory to `<run>/fixtures/` (`{{run.fixtures}}` in a plan step).
The files are test data. Do not correct them.

| File | Purpose |
| --- | --- |
| `req-valid.md` | A complete REQ file with frontmatter that parses (CLI `req-parse`, `lint`). |
| `req-broken.md` | The same REQ without its mandatory `## Level` section: it does not parse (`req-parse`, `lint`, and the target of the `repair` prompt, which copies it into the data directory and deletes it after the repair). |
| `non-canonical.md` | Markdown that `mdformat` changes (setext headings, `*` bullets, a list numbered `1.` three times, blank lines). |
| `broken.puml` | A PlantUML source without `@enduml` and with an arrow that has no target. |
| `valid.puml` | A small valid sequence diagram: the text of the `plantuml` area's `validate_plantuml` and `plantuml_encode` steps, encoded by the `cli` area's `plantuml-encode` step (the same expected encoding). |
| `adopt.svg` | An SVG image with a root `title` and without a specmgr block, as another tool exports it: the `svg` area adopts it with `adopt_svg` (the file stays unchanged). |
| `prompt-image.svg` | An SVG image without a root `title`: the `create_svg` prompt adopts it with the `title` parameter. |
| `parse-failure/<d>/...` | One broken document per whole-body domain for the parse-failure steps. |

## The parse-failure fixtures

Each file has valid frontmatter with a fixed id, and a body that has only the title and
one paragraph, so the document exists but does not parse. The file name is the name
`create_<d>` writes (`<id>-<slug>.md`, the sharded layout of feat-245), so `get_<d>(id)`
finds the file and returns a `ParseFailureResult`. A domain plan creates the English shard
directory of the fixture (`docs/<d>/en/ba/`: every fixed id starts with `baddc0de`), copies
its file there with `cp`, calls the tools, and removes exactly that file with `rm`. The
`feat` fixture is a feature folder (`feat-0-agent-test-broken/README.md`), copied into the
feature base directory. The `svg` fixture is an SVG file (`<id>-<slug>.svg`) with a valid
specmgr block and a body that the security allowlist rejects (an `onclick` event handler).
The leftover check looks for these ids.

| Domain | Fixed id |
| --- | --- |
| `req` | `baddc0de-0277-4000-8000-000000000001` |
| `uc` | `baddc0de-0277-4000-8000-000000000002` |
| `tsk` | `baddc0de-0277-4000-8000-000000000003` |
| `qa` | `baddc0de-0277-4000-8000-000000000004` |
| `prb` | `baddc0de-0277-4000-8000-000000000005` |
| `gol` | `baddc0de-0277-4000-8000-000000000006` |
| `rsk` | `baddc0de-0277-4000-8000-000000000007` |
| `dec` | `baddc0de-0277-4000-8000-000000000008` |
| `sop` | `baddc0de-0277-4000-8000-000000000009` |
| `feat` | `feat-0-agent-test-broken` |
| `vcr` | `baddc0de-0277-4000-8000-000000000011` |
| `sysrs` | `baddc0de-0277-4000-8000-000000000012` |
| `txt` | `baddc0de-0277-4000-8000-000000000013` |
| `set` | `baddc0de-0277-4000-8000-000000000014` |
| `svg` | `baddc0de-0277-4000-8000-000000000015` |
