---
classification: null
created: '2026-12-22T15:04:04.204+01:00'
id: 4001711d-050e-4f7c-aa1d-d8d996ea6c26
status: draft
type: txt
updated: '2026-12-22T15:04:04.204+01:00'
version: 1.0.0
---

# Design Draft: In-Process HTTP REST API for the SpecMgr MCP Server

Status: design draft for discussion, not a decision and not a feature plan. It started from the discussion on GitHub issue #315 (a read-only HTML viewer). The issue content is external and was used as context only.

## Idea

SpecMgr gets an optional HTTP REST interface that models the registered MCP tools and resources. A component outside SpecMgr (for example SpecVwr, or a React or other web UI) can then read, and optionally change, the documents over plain HTTP. Rendering markdown to HTML and every user interface stay outside SpecMgr.

The REST API runs in the same process as the MCP server. There is no separate `specmgr rest` command and no separate process.

## Why in-process

- The per-domain locks are process-local `threading.Lock` objects (`<domain>/tools/_lock.py`); there is no file lock. A separate REST process next to the stdio MCP process of a harness would do read-modify-write on the same files with no mutual exclusion, and lose updates. In the same process, REST and MCP calls share the same locks and the same `DocCache`.
- Two harness sessions on the same tree still run two processes. That gap exists today and is not in the scope of this draft.

## What is generated and what is written by hand

- Routes are generated from the public server API (`list_tools()` / `call_tool()`), never from SDK internals. Every REST call goes through `SpecMgrServer.call_tool`, so the error text is the same as on MCP.
- Verb mapping by name prefix: `get_*` and `list_*` are GET with query parameters; `create_*`, `update`, `edit`, `set_status`, `set_classification`, `validate` are POST with a JSON body (long `content` is never a query parameter); `delete` is DELETE.
- The OpenAPI document is built from the input and output JSON schemas the SDK already computes for each tool.
- Resources such as `specmgr://config` and `specmgr://version` get hand-written GET endpoints.
- Prompts are not exposed: they are LLM narrations and have no meaning for a UI.
- The generated `openapi.json` is committed, with a drift test (the same pattern as `docs/MCP.md`).

The generator itself is small (some hundred lines plus tests). The effort is in the decisions below.

## Open design decisions

### Untagged union return types

Examples: `get_req(...) -> ReqDocument | str | ParseFailureResult`; `edit`/`update` return a union of 15 frontmatter types plus `ParseFailureResult | ValidateResult`; `raw=True` returns a plain string. The schema is valid, but a generated client (for example TypeScript) can only tell the members apart by shape. Options:

- A REST envelope `{kind, value}`, MCP contract unchanged.
- A discriminator field in the models, which changes the MCP contract too.

This must be decided in Phase 1, because it shapes every generated client.

### Error and status-code mapping

One table, decided once:

- `ValueError` (caller usage, invalid id, invalid language) gives 400.
- `*NotFoundError` gives 404.
- `FileExistsError` gives 409.
- The non-raising structured results (`ParseFailureResult`, `ValidateResult`, `InvalidStatusResult`, `InvalidStatusTransitionResult`) give 200 with the result as body. They exist because of the MCP client `isError` truncation (DEC 519d1206 chain); over REST they are plain results.

### URL style

- Plain RPC style `/tools/{name}`: no design effort, honest about the RPC-shaped surface.
- Per-type paths (`/docs/req/{id}`): nicer, but needs one rule for each prefix and for the generic dispatch tools (`update(type=...)` and others).

## Transport cases

### MCP over streamable-http

The REST app is mounted (for example under `/api`) on the same Starlette app. It shares host, port, lifespan and the security middleware. No new listener.

### MCP over stdio (the usual harness setup)

The process has no HTTP server. REST starts a second listener (uvicorn), as a task in the same event loop from `_lifespan`.

- Lifecycle: the API exists only while a harness session runs `specmgr mcp`. A viewer without a running session finds nothing; the user can start `specmgr mcp -t streamable-http` instead.
- Ports: every harness session and every worktree starts its own stdio server, so a fixed port collides. Proposal: port 0 (the OS selects a free port) and a discovery file (port, PID, token; mode 0600) that the viewer reads, removed at shutdown.
- The REST listener must never break MCP: off by default, opt-in through a flag and environment variable registered in `_envregistry` and reported by `specmgr://config`; a failed bind is a warning on stderr and MCP continues; nothing is written to stdout (it carries the stdio JSON-RPC stream), so uvicorn logging must be configured explicitly; shutdown with the lifespan.

## Security

Binding to localhost alone is not sufficient: a browser can be made to send requests to localhost (DNS rebinding, CSRF from any open web page), and on a multi-user host every local user can reach the port.

- Bind to `127.0.0.1` only.
- A per-process bearer token (in the discovery file for the stdio case).
- Host and Origin header checks; no permissive CORS.
- Read-only by default; write endpoints behind a separate opt-in.
- Note: no `allowed_hosts` or DNS-rebinding configuration was found in `src/` for the existing streamable-http transport either. Check whether the MCP SDK applies its transport-security defaults when bound to localhost.

## Proposed phases

1. streamable-http mount, read-only, token plus Host/Origin checks, generated OpenAPI with a drift test, the union and envelope decision.
2. The stdio-side listener: port 0, discovery file, the never-break-MCP rules.
3. Only if needed: write endpoints behind their own opt-in.

## Alternatives considered

- A separate `specmgr rest` process: rejected (lost updates, see "Why in-process").
- Using MCP over streamable-http directly as the local API, with an MCP client SDK in the UI: no new contract, but less familiar for web developers and no OpenAPI codegen.
- A read-only snapshot export (`specmgr export --json`): one versioned JSON file with all parsed documents, parse failures, the reference graph and language variants; no server, no port, no auth. Lighter if the only consumer is a read-only viewer.
- Direct Python library import by a viewer: simplest, but the tightest coupling, and an AGPL question for the viewer.

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-22 12:00:00.000Z - Created

Initial design draft from the discussion of GitHub issue #315.
