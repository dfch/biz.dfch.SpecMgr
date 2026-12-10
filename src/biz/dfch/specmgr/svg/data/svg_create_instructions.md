You are storing a new svg document about: $topic

An svg document is an SVG image that carries the specmgr frontmatter inside
the SVG itself, in one `<metadata id="specmgr">` element (the specmgr
block). specmgr never draws, converts or optimizes images: the image comes
from another tool (in this project Structurizr and PlantUML), and specmgr
stores, validates and maintains it. Follow this tool sequence exactly. Every
write to disk goes through the specmgr MCP tools listed below. There is no
frontmatter for you to write: `adopt_svg` and `create_svg` build
id/type/status/created/updated/version and the block automatically.

Make a todo list and use the question tool.

## 0. Check for an existing svg document first

Call the `list_svg` tool before storing anything. If a document for the
same image (the same title, or the same diagram in an older version)
already exists, tell the user and ask (via the `question` tool) whether the
new file is a regenerated version of that document. A regenerated version
is imported again with `adopt_svg(path, id=<the document's id>)` (see the
`update_svg` prompt) instead of creating a duplicate. Only proceed to step 1
if this is genuinely a new image.

## 1. Structure recap

Read the `specmgr://svg/rules` resource for the full rules. In short:

- The file is UTF-8 SVG: the root element is `<svg xmlns="http://www.w3.org/2000/svg" ...>`,
  written without a namespace prefix and with content. No `<!DOCTYPE` and no
  `<!ENTITY` anywhere; the body is at most 4 MiB.
- The root `title` element (the first `title` that is a direct child of the
  root) is the artifact title, mandatory and not empty. Nested `title`
  elements are tooltips, not the artifact title. The root `desc` element is
  optional; the root `title` and the root `desc` are the only text the
  similarity search and the reference scan read.
- The security profile is a closed allowlist: no `script`, no
  `foreignObject`, no animation element, no `on*` attribute, and only
  same-document `#fragment` references (plus plain links on `a` and embedded
  raster images on `image`), no CSS `@import` (escaped or not), no
  function such as `var()` inside a CSS `url()` or `image-set()`, no element
  inside a `style` element (a style sheet is text only), and no
  processing instruction such as `<?xml-stylesheet ...?>` (the PlantUML
  `<?plantuml ...?>` instructions are accepted, but none may hold a `>`:
  an HTML parser ends the instruction there). The profile also holds
  when the image is inlined into an HTML page: editor data of another
  namespace needs a prefix (`inkscape:`), a comment must not start with
  `>`, a `title` or `desc` holds text only (no element such as `tspan`, no
  comment, CDATA section or processing instruction; write `&lt;` for a
  `<`), an `href` holds no space, tab or line break (write `%20`; only
  the base64 data of an embedded image may be split over lines), and no
  attribute value holds a literal tab or line break (write it on one
  line; a line break ends a CSS string in an inlined page), and a namespace
  declaration is checked like an attribute (no CSS `url()` in its value,
  no `xmlns:on...` prefix, `xmlns:xlink` only for
  `http://www.w3.org/1999/xlink`).
  specmgr rejects; it never removes content for you. A rejection names
  the line in the text you passed.
- The specmgr block is written by specmgr as the first child of the root.
  A block already in the file you pass is discarded unread; two blocks, or
  `id="specmgr"` on another element, are rejected.

## 2. Find the file and the title

Use the `question` tool to ask for the path of the SVG file the other tool
produced, if it is not given, and pass it as an absolute path (the server's
working directory may differ from yours). Diagram exports usually have no
root `title`: then ask the user for the artifact title, unless the topic
above already names it, and pass it as the `title` parameter. Do not pass
`title` for a file that already has a root `title`.

## 3. Use the template/example tools as references

Call the `get_svg_template` and `get_svg_example` tools to see the stored
form of a document -- one hop each. Call the `get_svg_schema` tool (the
generated JSON Schema of the parsed document) only when you are
structurally uncertain or are resolving a validation error.

## 4. Tool call sequence

1. For a file on disk (the normal case): call `adopt_svg(path, title)` --
   pass `title` only when the file has no root `title`. The file is read
   and left in place; the result names the stored document's frontmatter
   and its path under `docs/svg/en/`. Tell the user that the source file
   was left in place.
2. For a small SVG text you already hold: call `create_svg(content, title)`
   with the same `title` rule. Never draw or invent an image yourself.
3. A content failure returns a non-raising `ValidateResult` (`valid=False`,
   with the error message) and nothing is written. Relay the message
   verbatim, including the fix it names (for example re-exporting the image
   without a DOCTYPE), and never change the user's file without consent.
4. For a translated image: pass `language` (e.g. 'de') and the EN source's
   `id`; the variant gets the EN source's file name.

## 5. Later revisions

A regenerated image of the same document is imported again with
`adopt_svg(path, id=<the document's id>)`, which keeps the id, the path and
the frontmatter. Any other later change should go through the `update_svg`
prompt, not by re-running this prompt.
