# biz.dfch.SpecMgr

<!-- mcp-name: io.github.dfch/biz-dfch-specmgr -->

[![License: AGPL-3.0-only](https://img.shields.io/badge/License-AGPL--3.0--only-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue.svg)
[![Lint and Test](https://github.com/dfch/biz.dfch.SpecMgr/actions/workflows/ci.yml/badge.svg)](https://github.com/dfch/biz.dfch.SpecMgr/actions/workflows/ci.yml)
![Coverage](docs/coverage.svg)
[![TestPyPI version](https://img.shields.io/badge/dynamic/json?url=https://test.pypi.org/pypi/biz-dfch-specmgr/json&label=TestPyPI&query=$.info.version&color=orange)](https://test.pypi.org/project/biz-dfch-specmgr/)
[![PyPI version](https://img.shields.io/badge/dynamic/json?url=https://pypi.org/pypi/biz-dfch-specmgr/json&label=PyPI&query=$.info.version&color=blue)](https://pypi.org/project/biz-dfch-specmgr/)
[![PyPI downloads](https://img.shields.io/pypi/dm/biz-dfch-specmgr.svg)](https://pypistats.org/packages/biz-dfch-specmgr)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-io.github.dfch%2Fbiz--dfch--specmgr-8A2BE2.svg)](https://registry.modelcontextprotocol.io/?q=io.github.dfch/biz-dfch-specmgr)

An artifact manager for system specifications.

This project is an **MCP server** that you can use to manage different
specification artifacts — see [Concepts](#concepts) for the full list of
artifact types and how they relate, and [MCP Server](#mcp-server) /
[docs/MCP.md](docs/MCP.md) for the tool/resource/prompt reference.

The **MCP server** (and the management **CLI**) are optional. You install
them as "extras" (see [Installation](#installation)).

## Table of Contents

- [Concepts](#concepts)
- [Installation](#installation)
- [CLI Usage](#cli-usage)
- [UC → PlantUML Diagrams](#uc--plantuml-diagrams)
- [Reference Graph Diagrams](#reference-graph-diagrams)
- [SVG Images](#svg-images)
- [MCP Server](#mcp-server)
- [Installing the specmgr Harness Files](#installing-the-specmgr-harness-files)
- [Usage](#usage)
- [Referencing Artifacts](#referencing-artifacts)
- [Upgrading to the Sharded Layout](#upgrading-to-the-sharded-layout)
- [Multi-Language Artifacts](#multi-language-artifacts)
- [Development](#development)
- [Testing](#testing)
- [Make a Release](#make-a-release)
- [License](#license)

## Concepts

Every artifact is a plain markdown file with a YAML frontmatter block on
disk (an SVG image, type `svg`, carries the same frontmatter inside the
file) — git-friendly, diffable, and readable/editable by hand. The
filesystem is always the source of truth; the MCP server wraps it with
structured, validated read/write/list/status tools (see
[Usage](#usage)).

| Type | Purpose |
| --- | --- |
| QA — Question and Answer | Structured elicitation interview (organized by ISO/IEC 25010 characteristic) capturing stakeholder Q&A; usually where a new spec effort *starts* |
| GOL — Goal | High-level business goal — what the organization wants to achieve, above individual requirements |
| PRB — Problem Statement | Six-Sigma-style problem statement describing the problem a goal/requirement addresses |
| REQ — Requirement | A single system requirement (EARS-style phrasing), classified by ISO/IEC 25010 characteristic |
| UC — Use Case | Actor/system interaction describing a specific usage scenario |
| RSK — Risk | Risk-register entry: cause/trigger/consequence, 5x5 probability/impact assessment (initial + residual), TARA response strategy |
| DEC — Decision | General-purpose decision record (MADR-style), not limited to architecture |
| TSK — Task List | Checklist of implementation tasks, e.g. for a requirement or feature |
| VCR — Verification Case Record | Verifies **exactly one** REQ or UC; holds a collection of `AC-NNN` acceptance criteria (each with a DTAIS verification method) plus one overall coverage outcome (full/partial/none) |
| SOP — Standard Operating Procedure | Step-by-step operational procedure with RASCI responsibility assignment and approval lifecycle |
| FEAT — Feature | Development work-unit plan/progress tracking (`.specmgr/feat/<id>/README.md`) |
| SYSRS — System Requirements Spec | Aggregates GOL/PRB/QA/UC/REQ/RSK/DEC/VCR via cross-reference lists into one navigable spec; its structure follows **ISO/IEC/IEEE 29148:2018** (Systems and software engineering — Life cycle processes — Requirements engineering), with a few specmgr-only additions (e.g. `## Decisions`, `## Risks`) |
| SVG — SVG Image | An SVG image (for example a Structurizr or PlantUML export) that carries the specmgr frontmatter inside the file, in a `<metadata id="specmgr">` element; specmgr stores, validates and maintains the image, it never draws one (see [SVG Images](#svg-images)) |
| TXT — Free-Form Text | Generic, minimally structured catch-all for unstructured markdown that does not warrant a dedicated domain (ad hoc notes, meeting minutes, review/audit write-ups, scratch analysis); free body (any markdown, incl. H2..H6) plus a mandatory newest-first `## Updates` log |

A typical spec effort starts with a **QA** elicitation interview, which
surfaces **GOL**s (goals) and **PRB**s (problems). Those inform **REQ**s
and **UC**s, which get risk-assessed (**RSK**) and backed by
**DEC**isions, verified via one **VCR** per REQ/UC (each collecting its
acceptance criteria), and tracked via **TSK** task lists. A **SYSRS**
ties all of it together into one ISO/IEC/IEEE 29148-structured
specification. **SOP** and **FEAT** support the process itself rather
than sitting in this chain, and **TXT** is the free-form catch-all that
likewise sits outside it (any markdown that does not warrant a dedicated
artifact type).

```
QA -> GOL / PRB -> REQ / UC -> RSK / DEC -> TSK, VCR -> SYSRS (aggregates all)
```

## Installation

SpecMgr requires Python 3.11 or later and is tested on Python 3.11, 3.12,
3.13 and 3.14.

As a library only (no CLI, no MCP server):

```bash
pip install biz-dfch-specmgr
```

With the CLI:

```bash
pip install "biz-dfch-specmgr[cli]"
```

With the MCP server:

```bash
pip install "biz-dfch-specmgr[mcp]"
```

With semantic-similarity search (`find_related`/`find_similar_text`, see
[Semantic Similarity Search](#semantic-similarity-search) below), add the
`similarity` extra on top of `mcp`:

```bash
pip install "biz-dfch-specmgr[mcp,similarity]"
```

Or with [uv](https://docs.astral.sh/uv/):

```bash
uv add "biz-dfch-specmgr[cli,mcp,similarity]"
```

## CLI Usage

With the CLI you can generate schema and documentation. We use these commands
in pre-commit hooks and `ci.yml`.

_No domain document-management commands (create/update/status/etc.) exist
in the CLI yet — those are currently MCP-only, see
[MCP Server](#mcp-server). The CLI covers `version`, `mcp` (below), a
handful of cross-cutting/doc-generation commands, and the diagram commands
— UC → PlantUML (see
[UC → PlantUML Diagrams](#uc--plantuml-diagrams)) and reference-graph (see
[Reference Graph Diagrams](#reference-graph-diagrams)) (`specmgr --help`
for the full list)._

```bash
specmgr version
specmgr lint [paths]... [--type T [--dir D]] [--all] [--skip-unrecognized]  # in-tree spec artifact parseability gate: full model-level parse of the paths (type inferred from the layout, --type overrides) or a --type/--all sweep (exit 0 every document parsed / 1 parse failure or missing mcp extra / 2 usage-or-resolution error or layout violation)
```

`specmgr lint` requires the `mcp` extra, like `specmgr diagram` (the
decoupling is tracked as issue #238).

A document of a UUID whole-body domain (every whole-body domain except
`feat`) that is not at `docs/<type>/<language>/<2-hex shard>/` is a layout
violation: the file is not parsed, and the report names the correct path
and a `mkdir -p … && git mv …` command that moves it there (see
[Upgrading to the Sharded Layout](#upgrading-to-the-sharded-layout)).
`--type T --dir D` accepts a domain directory (`docs/req`, all languages)
or one language directory (`docs/req/en`); a `--dir` that does not exist
is an error (exit 2). A docs root of another name that is explicitly
configured with `SPECMGR_DOCS_DIR` is placement-checked like `docs/`. The
full rule for where the placement check applies, and its known
limitations, are in the `specmgr lint` entry of [AGENTS.md](AGENTS.md).

## UC → PlantUML Diagrams

Specmgr can turn UC artifacts into PlantUML diagrams — deterministic
use-case and package diagrams, plus sequence diagrams attributed by the
agent flow.

**Sequence diagrams (agent path).** The `generate_uc_sequence_diagram` MCP
prompt (in OpenCode: the self-triggering `uc-diagram` skill or the
`/uc-diagram <id>` command) runs the frozen rulebook flow: the agent
attributes every `UNATTRIBUTED` message (asking via the `question` tool when
not confident), validates with `validate_plantuml`, and writes
`diagrams/uc/<id>.sequence.puml` host-natively — no specmgr tool writes
`.puml` files.

**Deterministic diagrams + tooling (CLI, deterministic-only — the CLI never
creates, overwrites, or diffs the agent-owned `*.sequence.puml` files):**

```bash
specmgr diagram uc <id>|all --out <dir> [--check]  # per-UC <id>.usecase.puml + package.puml; --check byte-diffs without writing (exit 0 ok / 1 diff / 2 usage-or-render error)
specmgr plantuml-check <path...>                   # validates any .puml through the chain (exit 0 valid / 1 invalid / 2 source misconfigured-or-unavailable / 3 inconclusive)
specmgr plantuml-encode <path|->                   # offline classic SoWkI… encoding
```

**Validation source.** Exactly three env vars, the first one **set** is the
only source used (no fall-through, no PATH discovery, no public default):
`SPECMGR_PLANTUML_JAR` (a plantuml.jar path), `SPECMGR_PLANTUML_BIN` (an
executable speaking the PlantUML CLI contract), `SPECMGR_PLANTUML_URL` (a
PlantUML server base URL). All unset ⇒ offline structure-only validation.
Diagram content is never sent to plantuml.com unless you set that URL.

The normative rulebook ships as the `specmgr://uc/plantuml` resource; the
full MCP surface is in [docs/MCP.md](docs/MCP.md).

## Reference Graph Diagrams

Specmgr can render the deterministic cross-reference network between its
artifacts (the `<TYPE> <id>` tag vocabulary behind the `list_references`
tool) as a PlantUML component diagram — one node per artifact (label = the
document title, truncated to the `SPECMGR_DIAGRAM_MAX_TITLE` limit, default
`40`), a stereotype + colour per artifact type (a frozen 16-entry palette),
nodes grouped into per-domain curly `component "TYPE" { … }` domain groups,
one label-free edge per unique reference (`{src} --> {dst}`), every edge
that lies on a cycle (self-loops and same-SCC ≥ 2) drawn with a red
label-free `-[#red]->` arrow, and every reference
whose target cannot be resolved on disk drawn as a top-level `<<UNRESOLVED>>`
node. Fully deterministic: the same registry and the same arguments always
emit byte-identical source.

**MCP tools.** `get_reference_diagram(type, id, depth=1, reverse=False,
include_feat=True, title=None)` renders one source document's reference
neighbourhood (the forward walk to `depth`, 1..5; `reverse=True` adds the
direct incoming references, additive and direct-only);
`get_reference_diagram_all(include_feat=True, title=None)` renders the
registry-wide graph. Both return the PlantUML source directly (no file
writes); the scoped tool accepts all 15 whole-body domains and returns
the non-raising `ParseFailureResult` for an existing-but-broken source; the
registry-wide tool never raises for content.

**CLI (writes the artifact, deterministic-only):**

```bash
specmgr diagram refs <type> <id> [--depth N] [--reverse] [--no-feat] [--title T] [--out diagrams/refs] [--check]  # scoped → <id>.refs.puml
specmgr diagram refs all [--no-feat] [--title T] [--out diagrams/refs] [--check]                                   # registry-wide → reference-graph.puml
```

`--no-feat` drops every FEAT node except the explicitly requested source
(then every edge touching a dropped node). Exit codes: `0` written / no
diff, `1` a `--check` diff (a missing file counts as differing) or the
missing `mcp` extra, `2` a usage-or-resolution error (wrong-format
`type`/`id`/`depth` — a bare `feat-NNN` is rejected, use `list_feat` to
discover the exact id — a missing source, an existing-but-broken source,
`all` combined with a source). Written artifacts carry no structure-only
header (checker-clean by construction).

**Validation.** `specmgr plantuml-check <path...>` (or the `validate_plantuml`
MCP tool over the source) validates the diagram through the same strict
chain as the UC diagrams (the three `SPECMGR_PLANTUML_*` source env vars,
see [UC → PlantUML Diagrams](#uc--plantuml-diagrams); all unset is the
offline structure-only floor).

**Label limit.** `SPECMGR_DIAGRAM_MAX_TITLE` (an int, default `40`) bounds
the resolved-node H1 labels (word-boundary cut + `…`; a set-but-invalid
value falls back to `40`); the `@startuml` diagram title is sanitized but
never truncated. Its set/valid/default/resolved status is reported by the
`diagram` section of the `specmgr://config` resource (the raw value is
never disclosed).

The normative rulebook ships as the `specmgr://reference-graph` resource;
the full MCP surface is in [docs/MCP.md](docs/MCP.md).

## SVG Images

The `svg` document type stores SVG images that other tools produce (in
this project Structurizr and PlantUML exports) as specmgr documents. The
frontmatter lives inside the image, in one `<metadata id="specmgr">`
element (the specmgr block); the body is the file without that block.
Documents live at `docs/svg/<language>/<id[:2]>/<uuid>-<slug>.svg`, the
same sharded layout as every other domain, and `svg` takes part in every
generic tool (`update`, `edit`, `set_status`, `set_classification`,
`delete`, `validate`), in `list_references` and the reference graph (the
`SVG` tag), in the similarity search, in `specmgr lint` and in the
language variants.

- **Adopting a file.** `adopt_svg(path, title=None, id=None,
  language="en")` stores the SVG file at `path` (an absolute path) as a new
  document; the file itself is not changed or moved. Pass `title` when the
  image has no root `title` element (most diagram exports have none). With
  the `id` of an existing document the call imports the file again: a
  regenerated diagram, or a stored file whose block another tool (for
  example an optimizer) removed. `create_svg(content, title=None)` does the
  same for SVG text.
- **What is read.** The artifact title is the root `title` element; the
  text references and the similarity search read is the root `title` and
  the root `desc` only.
- **Security.** specmgr accepts only a closed allowlist of static SVG
  elements and attributes (no `script`, no `foreignObject`, no animation,
  no external loads) and rejects every other file; it never sanitizes. The
  `specmgr://svg/rules` resource holds the rules.
- **Status.** `draft`, `review`, `final` (`draft -> review -> final`,
  back to `draft` from either).

In [opencode](https://opencode.ai), the `specmgr-svg` skill
(`.opencode/skill/specmgr-svg/SKILL.md`) holds every `svg` task and the
adopt flow, and `/svg-adopt <path>` runs that flow for one file.

## MCP Server

Requires the `mcp` extra. The server exposes resources, tools, and prompts
for document management, plus cross-cutting utilities (e.g. markdown
formatting).

**The full, up-to-date list of every resource, resource template, tool, and
prompt — with parameters, MIME types, and descriptions — lives in
[docs/MCP.md](docs/MCP.md).** That document generated from the live server
registration by `specmgr mcp-docs` and kept in sync by a pre-commit hook and
a CI check.

### Environment Variables

Every document type stores its `.md` files in a base directory on disk —
the file is always the source of truth, re-read and re-parsed on every
tool call, so hand-editing a file between calls is safe. If you upgrade
from a release that stored documents directly in `docs/<type>/`, see
[Upgrading to the Sharded Layout](#upgrading-to-the-sharded-layout).

- Requirements (REQ) and future document types: share one root directory,
  configurable via the `SPECMGR_DOCS_DIR` environment variable (default
  `docs`), with each type's own subdirectory appended automatically (e.g.
  `docs/req` for requirements). Every such type directory holds
  per-language sharded subdirectories, English included
  (`docs/req/en/<id[:2]>/...`, the shard named by the id's first two hex
  digits); the base resolved for an omitted language is `docs/<type>/en/`.
- Features (FEAT): base directory defaults to `.specmgr/feat`, configurable
  via the `SPECMGR_FEAT_DIR` environment variable. This is FEAT-specific and
  not shared via `SPECMGR_DOCS_DIR`.
- PlantUML validation source (UC diagrams): `SPECMGR_PLANTUML_JAR` (a
  plantuml.jar path), `SPECMGR_PLANTUML_BIN` (an executable speaking the
  PlantUML CLI contract), and `SPECMGR_PLANTUML_URL` (a PlantUML server base
  URL) — the first one set is the only source used (no fall-through, no
  PATH discovery, no public default); all unset is the offline
  structure-only floor. See [UC → PlantUML Diagrams](#uc--plantuml-diagrams)
  for the how-to.
- Reference-graph diagram label limit: `SPECMGR_DIAGRAM_MAX_TITLE` (an int,
  default `40`) — the maximum length of a resolved node's H1 label in the
  `get_reference_diagram` / `get_reference_diagram_all` PlantUML diagrams
  (word-boundary cut + `…`; the diagram title itself is never truncated). A
  set-but-invalid value (empty, non-int, or < 1) falls back to `40`. Its
  set/valid/default/resolved status is reported by the `diagram` section of
  the `specmgr://config` resource (the raw value is never disclosed).

The `specmgr mcp` command's own transport settings are likewise
environment-driven: `SPECMGR_MCP_TRANSPORT` selects the transport (default
`stdio`; the allowed values are `stdio`, `sse`, and `streamable-http`), and
`SPECMGR_MCP_HOST` (default `localhost`) and `SPECMGR_MCP_PORT` (default
`8000`) are the bind address and TCP port, used only in
`sse`/`streamable-http` mode. The command's `--transport`/`--host`/`--port`
flags take precedence over the variables — see [Start the MCP
Server](#start-the-mcp-server) below for the options table.

The `find_related`/`find_similar_text` tools (semantic-similarity search,
requires the `similarity` extra) are turned off by setting the
`SPECMGR_SIMILARITY_DISABLED` environment variable (any value;
presence-based) — see [Semantic Similarity Search](#semantic-similarity-search)
below for the full behavior (install, the non-blocking background warmup at
server startup, the model cache location, and the structured unavailable
result both tools return when the feature is disabled or the backend/model
fails to load).

The semantic-similarity feature's model cache directory is the
`FASTEMBED_CACHE_PATH` environment variable (the third-party `fastembed`
backend's own variable, not a `SPECMGR_*` one): an unset or empty value
falls back to `<tempdir>/fastembed_cache` (e.g. `/tmp/fastembed_cache` on
Linux). The resolved directory is reported by the `similarity` section of
the `specmgr://config` resource — see [Semantic Similarity
Search](#semantic-similarity-search) below for the full behavior.

The `feat` domain's two background cache-warming phases (frontmatter and
full-parse, run by the same unified server-startup warmup thread as the
similarity warmup) are likewise turned off by setting the
`SPECMGR_FEAT_WARMUP_DISABLED` environment variable (any value;
presence-based) — see the background warmup paragraph of [Semantic
Similarity Search](#semantic-similarity-search) below for the thread's
full behavior and both opt-out flags.

`SPECMGR_TESTS_NO_DOTENV` is a presence-based test/CI sentinel (no
default; never set outside test runs): set to any value to skip the
CLI's module-level default `.env` load entirely, so a test run sees no
local (gitignored) `.env` configuration whatever the developer's machine
has.

All of the base directories above are resolved relative to the MCP server
process's own current working directory unless overridden by their env var
(or, for the shared `SPECMGR_DOCS_DIR` root, unless the server was started
with `--directory`/`uv run --directory` targeting your project). If that
CWD is not what you expect — e.g. after adding `specmgr` to an MCP host
per [Add to OpenCode](#add-to-opencode) below — read the `specmgr://config`
resource to see every domain's actually-resolved absolute base directory
and whether its env var is explicitly set, without needing shell access to
the server's host.

### Semantic Similarity Search

The `find_related` and `find_similar_text` tools rank documents by
semantic similarity using local sentence embeddings (no API keys, no
network at inference time). `find_related(type, id)` finds the documents
most related to an existing document; `find_similar_text(query)` finds the
documents most similar to a free-form query — e.g. a draft you have not
saved yet, for pre-creation dedup/discovery. Both tools always appear in
the tool list, regardless of whether the feature is installed or enabled:
when it is unavailable, each call returns a structured
`{available: false, reason, message}` result instead of raising.

**Install.** The tools need the optional `similarity` extra on top of
`mcp` — the exact commands are in [Installation](#installation)
(`pip install "biz-dfch-specmgr[mcp,similarity]"` or
`uv add "biz-dfch-specmgr[cli,mcp,similarity]"`). The backend is
`fastembed` running `BAAI/bge-small-en-v1.5` (CPU-only, ONNX Runtime,
384-dim).

**Model download and cache.** The model is downloaded once from the
Hugging Face Hub the first time it is loaded (network required at that
point only; after that, inference is fully offline). It is cached in
`$FASTEMBED_CACHE_PATH` if that environment variable is set, otherwise in
`<tempdir>/fastembed_cache` (e.g. `/tmp/fastembed_cache` on Linux).

**Background warmup at server startup.** Unless both
`SPECMGR_FEAT_WARMUP_DISABLED` and `SPECMGR_SIMILARITY_DISABLED` are set,
the server starts a single background daemon thread at startup that runs
three warmup phases, strictly in order: the `feat` frontmatter phase
(cheap: frontmatter plus H1 only), the `feat` full-parse phase (expensive:
the full `feat` corpus), and the similarity phase, which embeds the full
document corpus into the in-memory cache. Each phase is independently
gated by its own opt-out flag: `SPECMGR_FEAT_WARMUP_DISABLED` (any value;
presence-based) skips the two `feat` phases, and
`SPECMGR_SIMILARITY_DISABLED` (any value; presence-based) skips the
similarity phase, regardless of whether the `similarity` extra is
installed. With the extra missing, or with the model failing to load, the
similarity phase runs the availability probe inside itself and exits
immediately without cache writes (still never raising). The thread is
non-blocking — server startup never waits for it (the model load/download,
if needed, happens inside the thread, not on the startup path) — and a
mid-warmup failure is logged and swallowed, leaving the cache partially
warm. Its purpose is to keep the first tool call fast: against a cold
cache, `list_feat` scans and re-parses the whole `feat` corpus on the
request path, and the similarity tools embed the corpus on demand — both
can cost minutes of CPU.

**Opt-out.** Set `SPECMGR_SIMILARITY_DISABLED` (any value; presence-based)
to disable the feature without uninstalling the extra — e.g. to skip the
model download entirely, on a host where the model was never downloaded,
or to free the memory the model and cache use. Both tools stay registered
either way. Set `SPECMGR_FEAT_WARMUP_DISABLED` (any value; presence-based)
to skip the two `feat` cache-warming phases without any other effect —
e.g. on a host where `list_feat`/`get_feat` are rarely called. With both
opt-out flags set, no warmup thread is started at all.

**Introspection.** Read the `specmgr://config` resource for the feature's
static configuration — its `similarity` section reports whether the
`similarity` extra is installed, whether the opt-out flag is set, the
model name, and the resolved cache directory (static facts only; reading
the resource never loads the model or creates the cache directory), and
its `feat_warmup_disabled` field reports whether the `feat` warmup opt-out
flag is set — and the `specmgr://version` resource for the installed
`fastembed` version (`null` when the extra is not installed).

### Start the MCP Server

Start the server with the `mcp` command:

```bash
specmgr mcp
```

By default it runs over `stdio`, for MCP hosts that launch it as a
subprocess (see [Add to OpenCode](#add-to-opencode) below). It can also
run over SSE/network:

```bash
specmgr mcp --transport sse --host localhost --port 8000
```

Or over the spec-current `streamable-http` transport, which replaces the
legacy/deprecated `sse` transport for HTTP deployments:

```bash
specmgr mcp --transport streamable-http --host localhost --port 8000
```

| Option | Env var | Default | Description |
| -------------------- | ------------------------ | ----------- | -------------------------------- |
| `--transport` / `-t` | `SPECMGR_MCP_TRANSPORT` | `stdio` | Transport mode: `stdio`, `sse`, or `streamable-http` |
| `--host` / `-h` | `SPECMGR_MCP_HOST` | `localhost` | Bind address (SSE/streamable-http mode only) |
| `--port` / `-p` | `SPECMGR_MCP_PORT` | `8000` | TCP port (SSE/streamable-http mode only) |

### Add to OpenCode

To add the `specmgr` MCP server to your OpenCode configuration:

1. Open your OpenCode config file (typically `~/.config/opencode/opencode.json` or `~/.config/opencode/opencode.jsonc`)

2. Add a configuration to the `mcp` section (and use it via `stdio`).

   **A bare `uvx --from biz-dfch-specmgr[mcp] specmgr mcp` command with no
   `--directory` and no `SPECMGR_*_DIR` env vars is unsafe**: the server
   resolves every base directory (`docs`, `.specmgr/feat`, ...)
   relative to its own process's current working directory, which an MCP
   host is free to launch from anywhere — not necessarily your project
   root. Pick one of the two options below instead of the plain form:

   **Option A — pin the working directory with `--directory`** (a global
   `uv`/`uvx` flag, so it must come *before* `--from`):

   ```json
   "specmgr": {
     "type": "local",
     "enabled": true,
     "command": [
       "uvx",
       "--directory",
       "<path-to-your-project>",
       "--from",
       "biz-dfch-specmgr[mcp]",
       "specmgr",
       "mcp"
     ]
   }
   ```

   To also enable the [Semantic Similarity
   Search](#semantic-similarity-search) feature (`find_related`/
   `find_similar_text`), change `[mcp]` to `[mcp,similarity]` in the
   `--from` value above — see that section for install/runtime-activation
   details.

   **Option B — set the directory env vars explicitly** instead of (or in
   addition to) `--directory`:

   ```json
   "specmgr": {
     "type": "local",
     "enabled": true,
     "command": [
       "uvx",
       "--from",
       "biz-dfch-specmgr[mcp]",
       "specmgr",
       "mcp"
     ],
      "environment": {
        "SPECMGR_DOCS_DIR": "<path-to-your-project>/docs",
        "SPECMGR_FEAT_DIR": "<path-to-your-project>/.specmgr/feat"
      }
   }
   ```

   The same `[mcp]` -> `[mcp,similarity]` change in the `--from` value
   applies here too, to enable [Semantic Similarity
   Search](#semantic-similarity-search).

   Either option (or both together) makes the resolved base directories
   independent of wherever the MCP host happens to launch the server
   from. Whichever you choose, you can confirm it worked by reading the
   `specmgr://config` resource, which reports the actually-resolved
   absolute base directory for every domain and whether its env var is
   explicitly set.

   **Option C — run from a local source checkout (development).** Options
   A and B both use `uvx` (`uv tool run`), which resolves
   `biz-dfch-specmgr[...]` as a named package from the configured index
   (PyPI by default) into an ephemeral tool environment — they always run
   the *published* release, never local/unreleased changes. To instead run
   the project at a specific directory on disk — using its own
   `pyproject.toml`, lockfile, and source tree directly, including
   unreleased/`dev`-branch commits — use `uv run --directory
   <path-to-your-checkout>` (no `--from`, not `uvx`):

   ```json
   "specmgr": {
     "type": "local",
     "enabled": true,
     "command": [
       "uv",
       "run",
       "--directory",
       "<path-to-your-checkout>",
       "--extra",
       "mcp",
       "--extra",
       "similarity",
       "specmgr",
       "mcp"
     ]
   }
   ```

   This is the mechanism for contributors/developers pointing OpenCode at
   their own git checkout instead of the published package. Repeatable
   `--extra` flags (or `--all-extras` for everything) control which
   optional dependencies get synced into that local run, independent of
   what's published on PyPI — drop `--extra similarity` if you don't need
   [Semantic Similarity Search](#semantic-similarity-search).

3. Save the file and restart OpenCode

## Installing the specmgr Harness Files

Beyond the MCP server itself, this repo ships its agent harness files —
every markdown file under `.opencode/{agent,command,skill}/` (the
subagents, slash commands, and skills the commands above drive) — as a
single packaged bundle: the `specmgr://harness-bundle` MCP resource
(`application/json`), an `instructions` field carrying the complete
install protocol plus a `files` array with each file's `path` (relative
to `.opencode/`), `sha256`, and verbatim `content`. The bundle is
generated from the repo's own tree by the `specmgr harness-bundle` CLI
command and drift-guarded by a pre-commit hook and a CI check, so the
published bundle always matches the released `.opencode/` files
exactly. The [Add to OpenCode](#add-to-opencode) section above covers
the MCP server setup the harness files pair with — it is not repeated
here.

**Agent-driven install (recommended).** Ask your agent to install the
specmgr harness files: it reads `specmgr://harness-bundle` (discoverable
via the MCP host's resource listing) and follows the bundle's
`instructions` field — picking its harness config root via the harness's
own configuration skill (OpenCode: `customize-opencode`), writing every
file byte-exact (skipping sha256-identical ones, asking you via the
`question` tool before overwriting a differing one), re-verifying every
write, and reporting installed/skipped/updated/failed per file. The
install never reads, writes, or merges `opencode.json`.

**What gets installed.** Every `.opencode/agent/*.md` subagent,
`.opencode/command/*.md` slash command, and `.opencode/skill/*/SKILL.md`
skill of the published package — the bundle is all-inclusive on purpose,
since the commands' dependency closure (e.g. `/implement-feature`
driving `phase-orchestrator` → `phase-implementer`) needs the existing
agents too.

**Manual / Claude Code path.** Claude Code's structurally similar
`.claude/agents/*.md` and `.claude/commands/*.md` conventions (one
markdown file per agent/command, YAML frontmatter plus prose body) make
the bundle's files hand-portable: copy each file's frontmatter and body
into the matching `.claude/` file, translating the permission model. The
two models do not map one-to-one — OpenCode carries per-pattern
`bash`/`edit`/`read` permission rules (last matching rule wins), while
Claude Code's frontmatter takes a coarse tool allow-list (`tools:`) — so
a hand-ported file is a simplified equivalent, not an automatic
translation:

```yaml
# .claude/agents/ref-finder.md -- hand-ported from the bundle's
# agent/ref-finder.md: the description and the prose body are unchanged,
# and the OpenCode per-pattern permission rules (read/glob/grep/list
# allowed, edit/write/task/bash denied) collapse to a coarse read-only
# tool allow-list.
---
name: ref-finder
description: >-
  Lists and resolves the artifacts a single specmgr document references --
  its `<TYPE> <id>` cross-reference lines -- by calling the `list_references`
  MCP tool and reporting each referenced artifact's `type`/`id`/`title`/`path`,
  flagging any that could not be resolved on disk. Read-only -- never edits,
  writes, or commits.
tools: Read, Grep, Glob, mcp__specmgr__list_references
---

<the file's prose body, unchanged>
```

OpenCode's skills (`.opencode/skill/*/SKILL.md`) have no Claude Code
counterpart with the same self-triggering semantics; keep them as plain
reference documents if you need their content.

## Usage

Once connected, your AI assistant sees two kinds of tools per document
domain: **per-domain** tools (`create_<d>`, `get_<d>`, `list_<d>`,
`parse_<d>`, plus `get_<d>_example`/`get_<d>_template`), and **generic
dispatch** tools that take a `type=` parameter and behave the same way
across every domain: `update` (whole-body or line-range edits),
`set_status`, `set_classification`, `delete`, and `validate`. See
[docs/MCP.md](docs/MCP.md) for the full list.

The server also ships **prompts** (e.g. `create_req`, `update_req`,
`implement_task`) — guided, multi-turn interview flows that are the
intended way to author documents conversationally, rather than calling
tools one by one. Most MCP hosts surface these as slash commands or a
prompt picker.

Day to day, you don't need to know any tool names at all — just ask your
connected AI assistant in plain language, e.g.:

- "Create a new goal for reducing customer onboarding time."
- "List all open risks and show me the high-severity ones."
- "Draft a task list for requirement `<id>`."

To resolve the cross-references an artifact already carries, see
[Referencing Artifacts](#referencing-artifacts).

## Referencing Artifacts

specmgr documents cross-reference each other via `<TYPE> <id>` lines
in the structured locations (VCR's `## Verifies`, SYSRS's per-section
bullet lists, the `## Related Artifacts` section of REQ, GOL, DEC, SOP,
RSK, PRB, UC and VCR) and — anywhere in free-form
prose — via any of the 15 reference tags, one per document type
(`GOL`, `PRB`, `QA`, `UC`, `REQ`, `RSK`, `DEC`, `VCR`, `SYSRS`, `TXT`,
`SVG`, `SOP`, `TSK`, `SET`, `FEAT`), the `FEAT` tag carrying a feature's
own id (the full `feat-NNN-slug` or the bare `feat-NNN` number). In the
structured locations the id is a uuid, except in the `### Other Artifacts`
sub-section of `## Related Artifacts`, which accepts every tag, `FEAT`
with its `feat-NNN-slug` or `feat-NNN` id included. The tag is
case-insensitive and may be joined to its id by a dash, so a path-like
token such as `tsk-<uuid>` in prose counts as a reference too. The
`list_references` MCP tool resolves those references: point your
assistant at any artifact (`<type> <id>`) and it lists every
cross-reference tag in the artifact's body, each resolved to the
referenced document's type, id, title (its H1), and on-disk path.
Results are paged like every `list_*` tool; references that do not
resolve on disk come back as rows carrying an `error` (not a failure),
and any other free-form or non-conforming text is ignored.

In [opencode](https://opencode.ai), the `/refs <type> <id>` slash command
(`.opencode/command/refs.md`) wraps the same tool: it delegates to the
read-only `ref-finder` subagent (`.opencode/agent/ref-finder.md`), which
calls `list_references` and reports the rows, flagging any **NOT FOUND**
references. `/refs` requires opencode — the tool itself is plain MCP,
callable directly from any MCP client.

Also in [opencode](https://opencode.ai), the project-local
`specmgr-refs` skill (`.opencode/skill/specmgr-refs/SKILL.md`) is the
agent-initiated surface: it loads itself when a task matches
reference-retrieval phrasings, routes single-document requests to the
`list_references` tool, the `ref-finder` subagent, or the `/refs`
command, and codifies the graph, batch, and reverse workflows that
`/refs` and `ref-finder` do not cover.

## Upgrading to the Sharded Layout

**Breaking change.** Every document of the UUID whole-body domains (every
whole-body domain except `feat`: `req`, `uc`, `tsk`, `qa`, `prb`, `gol`,
`rsk`, `dec`, `sop`, `vcr`, `sysrs`, `txt` and `set`) now lives at
`docs/<type>/<language>/<id[:2]>/<uuid>-<slug>.md`. English documents are
under `en/`, the shard directory is the first two characters of the
document id, and new file names have no `<type>-` prefix. `feat` is
unchanged (`.specmgr/feat/<id>/README.md`).

A document that is still in the old flat location
(`docs/<type>/<type>-<uuid>-<slug>.md`) is not listed by `list_<d>` and
not found by id (`get_<d>`, `update`, and the other id-based tools) until
you move it. There is no migration command and the old location is not
read.

To migrate, move each file into
`docs/<type>/en/<first two characters of its id>/`. You may keep the old
`<type>-` prefix in the file name: a document in its correct shard is
found by the id in its frontmatter, whatever its file name. Only new
documents are written without the prefix.

`specmgr lint <path>` finds a misplaced file. It exits with code 2 and
prints the correct path and a command that moves the file:

```console
$ specmgr lint docs/req/req-e4c46f85-3e38-496f-9a53-c8d8851e351c-maximum-engine-temperature.md
✗ docs/req/req-e4c46f85-3e38-496f-9a53-c8d8851e351c-maximum-engine-temperature.md (req): layout violation: missing language directory; correct path: docs/req/en/e4/req-e4c46f85-3e38-496f-9a53-c8d8851e351c-maximum-engine-temperature.md
  move it: mkdir -p docs/req/en/e4 && git mv docs/req/req-e4c46f85-3e38-496f-9a53-c8d8851e351c-maximum-engine-temperature.md docs/req/en/e4/req-e4c46f85-3e38-496f-9a53-c8d8851e351c-maximum-engine-temperature.md
summary: linted=0 failed=0 skipped=0 layout=1
```

Two more things change with the layout:

- The `ref` value of a `list_<d>` row is the file name without `.md`, so
  it is now `<uuid>-<slug>` instead of `<type>-<uuid>-<slug>` (a moved file
  that keeps its prefix keeps its old `ref`). `ref` is not an input of
  `get_<d>`; use `id`.
- The `specmgr://config` resource reports the `base_dir` of each of these
  domains ending in `/en` (for example `<docs root>/req/en`).

## Multi-Language Artifacts

The same artifact can exist in several languages. Every language —
English included — is a sharded `docs/<type>/<language>/` directory
(`<language>` is a lowercase two-letter code such as `en` or `de`), and
each document lives in its own two-hex-digit shard subdirectory,
`docs/<type>/<language>/<id[:2]>/<id>-<slug>.md` (the shard named by the
first two hex digits of the id), under the **exact same file name** as its
English source, with the **same `id`** and the identical frontmatter and
body structure. The language lives in the file's location only — there is
no `language` frontmatter field. It applies to the domains
`req`, `uc`, `tsk`, `qa`, `prb`, `gol`, `rsk`, `dec`, `sop`, `vcr`,
`sysrs`, `txt`, `set` and `svg` (an `svg` variant is a translated image,
`docs/svg/<language>/<id[:2]>/<id>-<slug>.svg`; it has no headings, so the
heading rules below do not apply to it).

**`feat` is always English**, permanently: no `feat` tool, resource or
prompt takes a `language`, and the generic tools reject a non-default
`language` for that type (`language="en"`, the default, is accepted and
behaves as before).

- **Reading and writing.** `get_<d>`, `list_<d>` and `create_<d>`, and
  the generic `update`, `edit`, `set_status`, `set_classification` and
  `delete` tools take an optional `language` (default `"en"`; leaving it
  out behaves exactly as before). `list_<d>(language="de")` lists only
  the German variants, `list_<d>(language="fr")` only the French ones. A
  variant is created from an existing English document:
  `create_<d>(content, language="de", id=<id of the EN source>)`.
  `validate` stays English-only. For the French typography rules of the
  headings (space before `?`, apostrophe, accented capitals, sentence
  case) see `specmgr://i18n` section 3.1. The German fixed-text headings
  (the headings the table maps) use "ss", never `ß`
  (`Sicherheit und Vorsichtsmassnahmen`); a free heading in a `txt` body or
  a `set` `## Description` is not checked against the table, so a free
  heading with `ß` is accepted (in a `set`, a free heading that equals a
  table key is read as its canonical heading). See `specmgr://i18n`
  section 3.2.
- **Headings.** A translated heading is mapped back to its canonical
  English heading through a per-language table, so a variant is checked
  against the exact same schema as the English document. The file keeps
  its translation. Closed-vocabulary values (`status`, `classification`,
  RSK `Strategy`/`Probability`/`Impact`, VCR `Coverage` and `AC-NNN
  (Method)`, `Option N:`/`Step N:` tokens, `[ ]`/`[x]`, cross-reference
  tags, SOP lifecycle values) are never translated, and neither is the
  PRB `problem_statement` sentence.
- **Translating.** The MCP prompt `translate_artifact` (`type`, `id`,
  `language`, optional `source_language`) drives the translation; the
  resources `specmgr://i18n` and `specmgr://i18n/headings/{language}`
  document the rules and return a language's heading table. In
  [opencode](https://opencode.ai): the `translate-artifact` skill and
  `/translate <type> <id> <language> [source_language]`. No tool
  translates by itself — the model does the translating around the
  deterministic tools.
- **Status and drift.** `list_languages(type, id)` reports the languages
  an artifact exists in. `check_translation_drift(type, id, language)`
  reports structural drift (missing, extra or reordered sections) and
  staleness (the English source is newer than the translation). For an
  `svg` image structure is not compared: only staleness and a variant that
  fails to parse are reported. In
  opencode: the `translation-status` skill and
  `/translation-status <type> <id> [language]`.
- **English-only search and references.** `find_related`,
  `find_similar_text`, `list_references` and `get_reference_diagram(_all)`
  never see a language variant: a hit or a resolved reference is always
  the English document.
- **Adding a language.** Add one file,
  `src/biz/dfch/specmgr/general/data/headings/<language>.json` — a flat
  JSON object `{"<translated heading>": "<canonical English heading>"}`
  that covers exactly the fixed-text headings of the document models, with
  distinct values. An entry may map a heading to itself when the translated
  word is the English word (an identity entry, for example
  `"Description": "Description"` in `fr`). No code change is needed. The
  drift test `tests/general/models/test_heading_table_drift.py` checks every
  shipped table and names each missing or surplus heading. It also rejects
  a key that appears twice in the raw file (naming the key and every
  canonical heading mapped to it), a key that is not in Unicode NFC, a
  key that contains a no-break space (U+00A0, U+202F) or a typographic
  apostrophe (U+2019), and a key that breaks a rule of its own language
  (a German key never contains `ß` (U+00DF) or `ẞ` (U+1E9E); the German
  fixed-text headings use "ss"). Without a table file a
  language code is rejected when a document of that language is read or
  written.
- **Titles and headings.** Only the section headings (levels 2-6) are
  mapped through the table. The document title (the level-1 `#` line) is
  free text in every language and is never looked up or rewritten, even
  when it equals a table entry (a German title `Quelle` stays `Quelle`).

## Development

### Install dev dependencies

```bash
uv sync --all-extras
```

The development default is Python 3.14 (`.python-version` holds `3.14`, so
any 3.14 patch release works). CI runs the tests on 3.11, 3.12, 3.13 and
3.14 and runs the generated-documentation drift checks on exactly Python
3.14.11, because the generated API docs differ between Python releases;
regenerate `docs/` with that interpreter
(`uv run --frozen --all-extras --python 3.14.11 specmgr docs`).

### Install pre-commit hooks (one-time)

```bash
uv run --frozen --all-extras pre-commit install
```

`uv sync` only installs Python dependencies into the venv — it never
registers the hooks from `.pre-commit-config.yaml` with git, so run
this once per clone before your first commit. It installs three hooks:
`.git/hooks/pre-commit` (every file check), `.git/hooks/commit-msg`
(one check, `no-claude-co-author`, which rejects a commit message with a
`Co-authored-by: Claude ...` trailer line, in any case; other co-authors
and other mentions of the word pass), and
`.git/hooks/pre-push`, which runs one check only, the full-corpus
`specmgr lint --all` sweep (`specmgr-corpus-sweep`, a few minutes), and
only for a push of the checked-out `HEAD` to `dev`: a push to any other
branch skips it at once, and a push to `dev` of another commit is refused
(the sweep reads the working tree). A push that carries the remote's whole
history (e.g. `dev` pushed to an empty remote) names no pushed commit to the
hook, so the local side of the refspec is compared with `HEAD` instead: a
different commit is refused; when it is `HEAD`, is unset or empty, or
cannot be resolved, the working tree is swept as it is. The CI job
`lint-corpus` runs the same sweep on every push to `dev` and is the
authoritative gate.

Existing clones installed before the pre-push or commit-msg hook existed
run `uv run --frozen --all-extras pre-commit install` once again to get
them. The hooks directory is shared by every git worktree of a clone, so
run it from the main checkout, not from a worktree (a hook pointing at a
deleted worktree's venv breaks every commit and push). Known limitations of the local
pre-push check (CI covers each of them): only one ref of a push is
checked, the first one (in the order git passes the refs, not the
command-line order) that is not a deletion and has something new to check,
so push `dev` on its own; a push that creates `dev` on a remote at commits
the remote already has runs no pre-push check at all (a fast-forward of an
existing `dev` is checked); untracked documents and staged but uncommitted
changes in the working tree are swept too (pre-commit stashes only unstaged
changes); and every push fails while `.pre-commit-config.yaml` has
unstaged changes or the index has unmerged paths. `git push --no-verify`
bypasses the local check in an emergency.

The commit-message check also runs in CI (workflow "Commit messages",
`.github/workflows/commit-messages.yml`) on every pull request and on every
push to `dev` and `main`, so it also covers commits made without the hook
and the message of a squash-merge commit. Run the same check locally over a
range of commits:

```bash
scripts/check-commit-messages.sh origin/dev..HEAD
```

Three file checks keep the license information complete
([REUSE](https://reuse.software/), see [License](#license)): `reuse-lint-file`
checks that every staged file has license and copyright information, from its
own SPDX header or from `REUSE.toml` (a file under an annotated directory is
covered; a new top-level file or directory needs an annotation in `REUSE.toml`); `reuse-lint` runs the full `reuse lint` when `REUSE.toml` or
`LICENSES/` change, and reads the working tree, so an untracked file without
license information fails it too; `check-notice` checks, when `pyproject.toml`,
`uv.lock`, `NOTICE` or `scripts/check_notice.py` change, that `NOTICE` has one entry per direct runtime
dependency with the license the package declares. Never run `reuse annotate`
on `docs/` or `.specmgr/`: a header before the frontmatter breaks a specmgr
document. CI ("Lint and Test") runs the full `reuse lint`, the `NOTICE` check
and the release's `reuse spdx` command on every run. `reuse` needs the system
library `libmagic` (via `python-magic`): it is present on most Linux systems;
on macOS install it with `brew install libmagic`.

### Run linters

```bash
uv run --frozen --all-extras ruff format --check
uv run --frozen --all-extras ruff check
uv run --frozen --all-extras pylint $(git ls-files '*.py')
uv run --frozen --all-extras reuse lint                       # license and copyright of every file (REUSE.toml)
uv run --frozen --all-extras python scripts/check_notice.py   # NOTICE lists the direct runtime dependencies
```

### Run tests

```bash
uv run --frozen --all-extras pytest -n auto --cov=src --cov-report=
```

## Testing

You can exercise the MCP server directly with the
[MCP Inspector](https://modelcontextprotocol.io/docs/latest/tools/inspector),
in either its CLI (scriptable) or TUI (interactive terminal) client.

### Prerequisites

- The `mcp` extra installed (see [Installation](#installation)), so
  `.venv/bin/specmgr` exists.
- [`npx`](https://docs.npmjs.com/cli/v10/commands/npx) (ships with Node.js,
  version 22.19.0 or newer) — no separate Inspector install is required, it
  runs on demand via `npx @modelcontextprotocol/inspector`.

Point the Inspector at the venv's `specmgr` binary directly (rather than at
`uv run specmgr mcp`) so none of `uv run`'s own flags (e.g. `--frozen`) are
mistaken for Inspector flags:

```bash
npx @modelcontextprotocol/inspector --tui .venv/bin/specmgr mcp
npx @modelcontextprotocol/inspector --cli .venv/bin/specmgr mcp --method tools/list
```

### CLI examples

Each CLI invocation connects, runs one request, prints the result, and
exits — useful for scripting or a quick smoke test.

Get the `specmgr://version` resource:

```bash
npx @modelcontextprotocol/inspector --cli .venv/bin/specmgr mcp \
  --method resources/read --uri specmgr://version
```

List task lists via the `list_tsk` tool:

```bash
npx @modelcontextprotocol/inspector --cli .venv/bin/specmgr mcp \
  --method tools/call --tool-name list_tsk
```

Get one task list via the `get_tsk` tool (replace `<id>` with a real task
list id from the `list_tsk` output above):

```bash
npx @modelcontextprotocol/inspector --cli .venv/bin/specmgr mcp \
  --method tools/call --tool-name get_tsk --tool-arg id=<id>
```

Add `--format json` to any of the above to get machine-readable output,
e.g. piped into `jq`.

### Connecting with the TUI

```bash
npx @modelcontextprotocol/inspector --tui .venv/bin/specmgr mcp
```

This launches the server as an ad-hoc stdio target and opens the terminal
UI with it preselected (unlike the CLI, the TUI has no `--server <name>`
flag — it lists whichever servers are available and you pick one, though
with a single ad-hoc target there is nothing else to pick). **Press `c` to
connect**, then use the tabs to explore:

- `t` — **Tools** tab: browse and call tools (e.g. `get_tsk`) with a
  form-based input.
- `r` — **Resources** tab: browse and read resources (e.g.
  `specmgr://version`, `specmgr://iso25010`).
- `m` — **Prompts** tab: list and render prompts.
- `p` — **Protocol** tab: raw JSON-RPC request/response history, useful
  for debugging.
- `o` — **Console** tab: `stderr` from the connected `specmgr mcp`
  process (tracebacks land here).
- `c` / `d` — connect / disconnect; `Esc` or `Ctrl+C` — exit.

The TUI requires a real TTY (raw-mode support) and does not run in a
headless CI job — use the CLI client there instead.

## Make a Release

The normative release procedure is the SOP
[Perform a release of biz.dfch.SpecMgr](docs/sop/en/98/98537416-0e6e-4a02-925f-974a17bfa10a-perform-a-release-of-biz-dfch-specmgr.md)
(SOP `98537416`). Where this section, the script, or the command ever
disagree with the SOP, the SOP wins.

### Using the OpenCode command (recommended)

```
/release [X.Y.Z | patch | minor | major] [--dry-run]
```

The command drives the staged script and performs the SOP's agent-judgment
steps: it confirms the resolved version with you, curates the changelog's
`[Unreleased]` section, pauses at the merge gate before `dev` is merged
into `main`, and triages failures without ever auto-retrying.

### Using the script directly

Each SOP step maps to a deterministic, idempotent stage (the SOP carries
a manual fallback command for every step):

```bash
scripts/release.sh resolve minor         # print the target version (e.g. 0.15.0); no mutation
scripts/release.sh precheck 0.15.0       # fail-fast pre-release checks, incl. reuse lint, the NOTICE check, the feat closeout gate and the previous-release branch cleanup
scripts/release.sh bump 0.15.0           # pyproject.toml + uv.lock
scripts/release.sh changelog 0.15.0      # [Unreleased] -> dated section
scripts/release.sh commit-push 0.15.0    # 3-file release commit, push dev, wait for CI
scripts/release.sh pr-create 0.15.0      # dev->main release PR, wait for checks (no merge)
scripts/release.sh pr-merge 0.15.0       # ff-only merge (after maintainer go-ahead)
scripts/release.sh tag-push 0.15.0       # tag on main, push the tag, back to dev
scripts/release.sh publish-wait 0.15.0   # the four publish.yml jobs
scripts/release.sh release-notes 0.15.0  # verify the release (sdist, wheel, SPDX listing) + set the GH release notes
scripts/release.sh status 0.15.0         # where does this release stand?
scripts/release.sh all 0.15.0            # the whole chain, TTY only (interactive merge gate)
```

`precheck` ends with two sub-items added by feat-233 (issue #233): the
**feat closeout gate** — every `.specmgr/feat/feat-*/` folder shipped in
the current release window (since the last tag) must be closed out to
`status: done` in its README frontmatter, and a violation fails the
precheck with one actionable line per offending feat (remediation: close
out the named feats to `done` on `dev`, commit, re-run `precheck`); and
the **previous-release branch cleanup** — stale `feat-*`/`fix/*` branches
from the previous release or older are deleted on the local and `origin`
side, each deletion proven by the branch's merged PR and guarded by four
hazard checks (`--dry-run` makes this sub-item report-only: the
would-delete/would-keep table, no ref is deleted).

Before those, `precheck` runs `reuse lint` (every file has license and
copyright information) and `scripts/check_notice.py` (`NOTICE` lists the direct
runtime dependencies) (feat-318, issue #318). The publication workflow attaches
the SPDX listing `biz-dfch-specmgr-<version>.spdx`, generated by `reuse spdx`,
to the GitHub release next to the sdist and the wheel; `release-notes` fails and
`status` flags the release when it is missing.

Changelog *curation* (SOP step 3) is an agent or manual step: the
`changelog` stage only moves the already-curated `[Unreleased]` section
into its dated form.

### Manual fallback

Follow the SOP step by step — each step carries a *Manual fallback*
paragraph. The essentials: bump the `version` in `pyproject.toml` and
move the `[Unreleased]` section of `CHANGELOG.md` into a new dated
`## [x.y.z] - YYYY-MM-DD` section; `uv lock`; commit exactly
`pyproject.toml` + `uv.lock` + `CHANGELOG.md` as
`chore(release): bump version to vX.Y.Z` and push to `dev`; once CI is
green, open the `dev` → `main` pull request and merge it
**fast-forward-only** (`git merge --ff-only dev` — never a merge commit or
squash: `main` must stay a strict ancestor of `dev`); then create
`git tag vX.Y.Z` on `main`, push the tag, and wait for the publish
workflow.

_Note: `.github/workflows/publish.yml` handles the rest of the release
automatically once the tag above is pushed — it builds and publishes the
`sdist`/wheel to TestPyPI then PyPI via Trusted Publishing (OIDC, no
stored token), creates the matching GitHub Release with the built
artifacts attached, and publishes `server.json` (repo root, the MCP
Registry publisher manifest — see the
[server.json format spec](https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/server-json/generic-server-json.md))
to the [MCP Registry](https://registry.modelcontextprotocol.io/?q=io.github.dfch%2Fbiz-dfch-specmgr)
via `mcp-publisher`/GitHub OIDC. `biz-dfch-specmgr` is live on
[PyPI](https://pypi.org/project/biz-dfch-specmgr/) and in the
[MCP Registry](https://registry.modelcontextprotocol.io/?q=io.github.dfch%2Fbiz-dfch-specmgr)
as of `v0.1.0`._

## License

[AGPL-3.0-only](LICENSE)

The repository follows the [REUSE](https://reuse.software/) specification:
`REUSE.toml` declares the license and copyright of every file that has no
header of its own (all documents, the generated files, the images), and
`LICENSES/` holds the license texts. A few files are third-party: the Code of
Conduct (CC-BY-4.0) and the text adapted from the Structurizr skill (MIT).
[`NOTICE`](NOTICE), shipped in the wheel and the sdist, lists the direct
runtime dependencies with their licenses and the third-party text bundled in
the package. From the release after v0.40.0 on, every GitHub release carries an
SPDX listing of all files.
