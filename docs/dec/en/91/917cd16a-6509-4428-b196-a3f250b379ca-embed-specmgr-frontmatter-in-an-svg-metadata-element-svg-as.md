---
classification: null
created: '2026-11-28T18:16:32.696+01:00'
id: 917cd16a-6509-4428-b196-a3f250b379ca
status: draft
type: dec
updated: '2026-11-28T18:16:32.696+01:00'
version: 1.0.0
---

# Embed specmgr frontmatter in an SVG metadata element; svg as the first non-markdown domain

## Context and Problem Statement

Every specmgr document type so far is a markdown file: a YAML frontmatter block, then a markdown body that the shared `models/md` engine parses. Issue #275 adds the document type `svg`: an SVG image that other tools produce (in this project Structurizr and PlantUML) and that specmgr stores, validates and maintains as an artifact with the regular frontmatter (`id`, `type`, `status`, `version`, `created`, `updated`, `classification`). specmgr never draws the image. An SVG file is XML, so the markdown frontmatter block cannot be put in front of it, and the questions are: where does the frontmatter live, what is the "body" that the generic tools (`update`, `edit`, `get_<d>(raw=True)`, `validate`) address, what happens when another tool rewrites or removes the frontmatter, and which SVG content does specmgr refuse because people open these files in a browser or an IDE preview. A spike on 60 files, 20 of them real Structurizr and PlantUML exports, and on eight rewriting tools (feature plan feat-275-svg, Phases 050 to 090) gave the facts for the answers.

## Decision Drivers

- The generic tools, the result contracts, the sharded per-language layout, the language variants, the reference vocabulary, the similarity search and the reference graph must apply to `svg` as they apply to every other UUID domain, without svg-only exceptions in their contracts.
- One file per document: the frontmatter must travel with the image when the file is copied, moved or committed.
- The file must stay a valid SVG that every viewer renders unchanged.
- Other tools rewrite SVG files. The design must not depend on what a given editor or optimizer keeps.
- Opening a stored file in a browser must not run script or load a remote resource; a blocklist cannot be shown to be complete.
- No new dependency: parsing uses the Python standard library only.

## Considered Options

- Option 1: one `metadata` element with `id="specmgr"` in the SVG namespace, whose character data is the YAML frontmatter, written as a CDATA section. Chosen.
- Option 2: the frontmatter in an XML comment.
- Option 3: the frontmatter as namespaced attributes on the root element.
- Option 4: a sidecar file next to the image.

## Decision Outcome

Option 1. An `svg` document is one SVG file with two parts: the specmgr block and the body.

**The block and the body model.** The specmgr block is the one `metadata` element in the SVG namespace whose `id` attribute is `specmgr`; its character data is the `---` delimited YAML frontmatter, the shape of every other domain's frontmatter. The body is the text of the file with the block removed. Wherever a generic contract speaks of the frontmatter and the body of a document, it means these two parts: `update`, `edit` and a raw read work on the body, `set_status` and `set_classification` rewrite the block only. The artifact title is the text of the root `title` element; it is part of the body, as the H1 is for a markdown document.

**Read by XML meaning, written in one canonical form.** The block is read by its XML meaning: a CDATA section and the equivalent escaped character data give the same frontmatter, and the block may be at any position in the file. A file is rejected when it has more than one block, when another element carries `id="specmgr"`, or when the block holds anything but character data. specmgr writes the block in one form at one place: `<metadata id="specmgr"><![CDATA[` + line break + the YAML + line break + `]]></metadata>`, as the first child of the root element, directly after the root start tag and preceded by one line break. A write removes whatever block the file had and inserts the canonical one.

**The round-trip properties.** Two properties define every write and replace byte-level splice rules: (P1) splitting a written file gives back exactly the frontmatter and the body that were composed; (P2) a write changes no character of the body. A file whose block another tool rewrote or moved is therefore put into the canonical form by the next write.

**A closed security allowlist.** specmgr rejects; it never sanitizes. An element in the SVG namespace is accepted only when its name is on a packaged list of static drawing elements; the list does not hold `script`, `foreignObject` or the animation elements, and every XHTML element is rejected. Event-handler attributes, `xml:base` and the URL-loading attributes are rejected; `href` and CSS `url()` are accepted only as a same-document fragment (plus plain links on `a` and embedded raster images on `image`); `@import` is rejected. The raw text must not contain `<!DOCTYPE` or `<!ENTITY`, which removes external entities and entity expansion before any XML parsing. The profile lowers the risk; it is not a sanitizer guarantee.

**Adopt from a path, no drop zone, no survival guarantee.** `adopt_svg(path)` is create-from-a-path, because megabytes of SVG text cannot be passed as a tool argument; with the `id` of an existing document it imports the file again for that document and keeps its `id`, its path and its file name. There is no drop zone: a `.svg` file is a document only at its shard position. specmgr gives no guarantee that the block survives another tool's save. A file whose block was removed is a document that fails to parse, and importing it again with its `id` is the recovery.

**Standard library only.** The parser is `xml.parsers.expat` on the UTF-8 encoding of the text; the block, the root start tag and the root `title` are located by their byte spans, so no hand-written XML scanner and no third-party XML package is needed.

### Consequences

- Good: the generic tools keep their contracts; `svg` needs adapters, not exceptions.
- Good: a tool that turns the CDATA section into escaped text, or that moves or reformats the block, does no harm; the next write restores the canonical form.
- Good: the frontmatter is in the SVG-native container for non-rendered data, so the image renders unchanged everywhere.
- Bad: an optimizer (for example `svgo`) removes the `metadata` element. The document then fails to parse until it is imported again; its `id` is recovered from the file name by the user, not by the parser.
- Bad: real files that use `foreignObject` (draw.io text labels), SMIL animation or a font embedded in CSS are refused and must be exported in another form.
- Bad: a DOCTYPE (older Illustrator and Inkscape exports), a prefixed root (`svg:svg`) and a self-closing root are refused; the message names the fix.
- `svg` is the first domain whose parser is not built on `models/md`; its failures are raised as subclasses of one `AssertionError` subclass, so the shared failure channels need no change.

### Confirmation

The spike (feature plan feat-275-svg, Phases 050 to 090) ran the prototype on 60 files: three of eight rewriters kept the block as CDATA, three turned it into escaped text with the YAML unchanged, `svgo` removed it, and none changed the YAML or moved the block; P1 and P2 held for every accepted file; the allowlist rejected all 37 attack samples and accepted all 20 generated files. The production code pins the same facts with tests over the fixture corpus `tests/fixtures/svg/corpus/` and the attack samples `tests/fixtures/svg/attacks/`.

## Roles and Responsibilities

### Accountable

dfch

### Responsible

- Claude Code agent
- dfch

## Tags

- svg
- frontmatter
- security

## Source

GitHub issue #275 and the spike of feature plan feat-275-svg (Phases 050 to 090), decided with the owner on 2026-11-28.

## Related Artifacts

### Decisions

- DEC ece4554b-725c-4f76-bc04-5d2b760363d2: Organize the codebase by document-type domain: domain-first hierarchy for tools/prompts/resources, shared versioned models
- DEC 36905d5b-8057-4294-8665-c7eed5534db0: Consolidate whole-body update and status-change tools into generic type-dispatched tools
- DEC 9abe91e7-99d2-48ba-9084-6a4da7d1e311: Shard document storage by uuid prefix
- DEC 38efdb66-8025-45c5-bbe8-45b25fc7a772: Multi-language artifact variants: directory layout, heading-mapping table, and language vocabulary
- DEC 33c5ab08-ff58-4c73-8c32-23abaf3838e3: Filesystem is the sole source of truth: no in-memory id-to-document cache

## Pros and Cons

### Option 1: A metadata element with a CDATA section

#### Pros

- `metadata` is the element SVG defines for non-rendered data; viewers ignore it and validators accept it.
- A CDATA section holds the YAML unescaped, so the frontmatter stays readable in a text editor and in a diff.
- An XML parser gives the same character data for a CDATA section and for escaped text, so reading by XML meaning survives the most common rewrite.
- The block is an element, so it has an exact byte span and can be removed and inserted without touching any other character.

#### Cons

- Optimizers remove `metadata` elements by default.
- A frontmatter value must not contain the CDATA end marker; such a value is rejected.

### Option 2: An XML comment

#### Pros

- A comment can stand before the root element, where a frontmatter block is expected by a reader.
- No element is added to the image.

#### Cons

- Editors and optimizers drop comments more often than `metadata` elements.
- A comment must not contain a double hyphen, and the YAML delimiter is three hyphens, so the frontmatter shape of every other domain cannot be written.
- A comment has no identity; finding "the" specmgr comment needs a text convention instead of an element name and an `id`.

### Option 3: Namespaced attributes on the root element

#### Pros

- Editors usually keep unknown namespaced attributes on the root.

#### Cons

- The frontmatter is no longer one YAML text: every field needs its own attribute and its own escaping, and the shared frontmatter parser and its error messages cannot be used.
- Every status change rewrites the root start tag, which is part of the body, so "a write changes no character of the body" cannot hold.

### Option 4: A sidecar file

#### Pros

- The image file is never changed.
- No security or survival question for the block.

#### Cons

- Two files per document: a copy, a move, a rename or a commit can separate them, and every tool, the lint and the layout would need a pairing rule.
- It breaks the model that one file is one document, on which the id lookup, the read cache and the sharded layout are built.

## More Information

- Feature plan and progress: `.specmgr/feat/feat-275-svg/README.md` (requirements REQ-003 to REQ-005, REQ-010, REQ-013).
- The limits are 4 MiB for the body and 64 KiB for the block, measured on the UTF-8 encoded text.

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-11-28T18:16:32.696+01:00 - Created

Written as Task 100.100 of feature plan feat-275-svg, from the decisions of 2026-11-28 recorded there.
