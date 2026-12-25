# The svg rulebook

An `svg` document is an SVG image that carries the regular specmgr
frontmatter inside the SVG itself. specmgr never produces, draws, converts
or optimizes images: it stores, validates and maintains SVG files that other
tools produce (in this project Structurizr and PlantUML). The decision
record is DEC 917cd16a-6509-4428-b196-a3f250b379ca.

## 1. The body model

An `svg` document is one SVG file with two parts:

- **The specmgr block**: the one `metadata` element in the SVG namespace
  whose `id` attribute is `specmgr`. Its character data is the YAML
  frontmatter, `---` delimited, with exactly the fields of every other
  domain's frontmatter (`id`, `type: svg`, `status`, `version`, `created`,
  `updated`, `classification`). The status is one of `draft`, `review`,
  `final` (`draft -> review`, `review -> draft`, `review -> final`,
  `final -> draft`).
- **The body**: the text of the file with the block removed. Wherever a
  tool speaks of the body of a document (`get_svg(raw=True)`, `update`,
  `edit`), it means this text, so the block is never part of what they
  address.

The block is read by its XML meaning: a CDATA section and the equivalent
escaped character data give the same frontmatter, whitespace around the YAML
is ignored, and the block may be at any position. A file is rejected when it
has more than one block, when an element other than an SVG `metadata`
element carries `id="specmgr"`, or when the block holds anything but
character data (a child element, a comment, a processing instruction).

specmgr writes the block in one canonical form at one place, as the first
child of the root element, directly after the root start tag and preceded
by one line break:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
<metadata id="specmgr"><![CDATA[
---
id: ...
type: svg
---
]]></metadata>
<title>The artifact title</title>
...
</svg>
```

A write removes whatever block the file had and inserts the canonical one;
it changes no character of the body, and it validates the complete new text
before it replaces the file. No frontmatter value may contain `]]>`.
`set_status(type="svg")` and `set_classification(type="svg")` rewrite the
block only, so the body stays byte-identical; a `classification` that
contains `]]>` or a character XML 1.0 does not allow is rejected before any
file access. `update(type="svg")` (whole body or line range) and
`edit(type="svg")` change only the addressed part of the body: a line-range
replace keeps every line outside the range, and the body's final line break
or its absence, unchanged, and `edit`'s `old_str` never matches inside the
block. The result must keep a root `title`. `delete(type="svg")` removes
the file (with `language`, only that language variant).

Content submitted to `create_svg`, `adopt_svg` and `update` (and the result
of an `edit`) is the body: one block inside it is removed without looking
at what it holds (invalid YAML and another document's `id` included), and
the block is written anew: a fresh frontmatter for `create_svg` and for a new
document of `adopt_svg`, the stored frontmatter with `updated` bumped for
`update`, `edit` and an `adopt_svg` import of an existing document. Content
with more than one block, or with `id="specmgr"` on another element, is
rejected.

## 2. The title

The artifact title is the whitespace-normalized text of the root `title`
element (the first `title` element that is a direct child of the root). It
is part of the body, mandatory and not empty, as the H1 is for a markdown
document. The file name's slug derives from the EN title when the document
is created and is never re-derived afterwards. The root `desc` element is
optional. Nested `title` and `desc` elements (tooltips) are not the
artifact title.

Diagram exports usually have no root `title`. Then pass the `title`
parameter of `create_svg` or `adopt_svg`; it is inserted, XML-escaped, as
the first child of the root (after the block once the block is composed in).
A `title` parameter for an image that already has a root `title` is
rejected: change the existing title with `edit` on the body, or import the
file again.

## 3. The accepted input form

A file is accepted only in this form, and each rejection names the cause
and the fix:

- UTF-8 text. A leading byte order mark is kept. An XML declaration that
  names another encoding (for example `encoding="ISO-8859-1"`) is
  rejected: save the file as UTF-8.
- The body is at most 4 MiB (4 194 304 bytes) and the block at most 64 KiB
  (65 536 bytes), both measured as UTF-8.
- No `<!DOCTYPE` and no `<!ENTITY` anywhere in the text (a plain scan
  before any XML parsing). Older editor exports (for example Illustrator)
  write a DOCTYPE, sometimes with an internal entity subset: export the
  image again without a DOCTYPE, or remove the DOCTYPE line and replace
  every entity reference by its value.
- Well-formed XML whose root element is `svg` in the SVG namespace
  (`http://www.w3.org/2000/svg`), written without a namespace prefix (a
  prefixed root such as `svg:svg` is rejected: declare
  `xmlns="http://www.w3.org/2000/svg"` and write the elements without a
  prefix) and with content (a self-closing root `<svg .../>` is rejected).
- A file with bytes that are not valid UTF-8 fails exactly like a markdown
  document with such bytes.

No schema validation and no render check are performed. Parsing uses the
Python standard library only.

## 4. The security profile

People open stored `svg` files in a browser or an IDE preview, embed them
through an `img` element, and inline them into HTML pages (documentation
sites do). The profile is a closed allowlist: what is not on it is
rejected. specmgr rejects; it never sanitizes. The profile is meant to hold
under both readings of a file: as an SVG document (opened directly or
through `img`) and as SVG markup that an HTML parser reads when the file's
text is inlined into an HTML page. **The profile lowers the risk, but it is
not a sanitizer guarantee**: embed a stored image through an `img` element,
where browsers never run scripts, rather than inline; the remaining risk is
named at the end of this section.

(a) Elements. An element in the SVG namespace is accepted only when its
name is on the list below. Every element in the XHTML namespace is
rejected. An element of any other namespace (editor data) is accepted only
when it is written with a namespace prefix (`inkscape:`, `sodipodi:`,
`rdf:`); an unprefixed one, also one in no namespace (`xmlns=""`), is
rejected (rule `foreign-element`), because an HTML parser ignores the
`xmlns` declaration and reads `<script xmlns="urn:x">` as a script. The
list holds the static drawing elements; it does not hold `script`,
`foreignObject` or the animation elements (`animate`, `set`,
`animateTransform`, `animateMotion`).

(b) Attributes, in every namespace: no attribute whose name starts with
`on`; no `xml:base` (by the XML namespace or by the prefix `xml:`); none of
the rejected attributes listed below. The same names hold for the prefix
of a namespace declaration, compared without regard to case, because an
HTML parser reads a declaration as an ordinary attribute: no
`xmlns:onload` and no `xmlns:` with the prefix of a rejected attribute
(`xmlns:src`). `xmlns:href` is rejected (rule `href`), and `xmlns:xlink`
is accepted only for the XLink namespace
(`xmlns:xlink="http://www.w3.org/1999/xlink"`), the namespace an HTML
parser maps the prefix `xlink:` to. Every other prefix is accepted
(`xmlns:inkscape`, `xmlns:sodipodi`, `xmlns:rdf`).

(c) `href` (in no namespace, in the XLink namespace, or written with the
prefix `xlink:` bound to any namespace, because an HTML parser maps the
prefix, not the namespace) is accepted only as a `#fragment`; on an `a`
element also as a relative reference or a link with one of the link
schemes below; on an `image` element also as a `data:image/<type>` URL of
one of the raster types below. An accepted `href` holds no whitespace,
anywhere (leading and trailing included), except inside the base64 payload
of an accepted `data:image/<type>;base64,` URL (a URL split over lines):
every space may be a tab or a line break (rule (h)), which an HTML parser
keeps and the URL parser removes, so `java<TAB>script:` is a `javascript:`
link and `/<TAB>/host` a network-path reference when the file is inlined.
Rule (c) therefore rejects a literal tab or line break in an `href` itself,
under the rule `href`. Write a space in a link as `%20`.

(d) CSS, in every element named `style` (in any namespace) and in every
attribute value: `url()` is accepted only with a `#fragment`, and `@import`
is rejected (so a font embedded in CSS is rejected too). The CSS is read the
way a browser reads it: it is cut into tokens by the
tokenizer of CSS Syntax Module Level 3, and every check runs over the tokens. So a comment outside a
string is dropped (a quote inside a comment starts no string, and
`ur/**/l(` is no `url(`), and a backslash escape is decoded inside its own
token (`@\69mport` is an `@import`, `u\72l(` a `url(`). An unquoted
`url(...)` and every string whose nearest enclosing function is a `url()`,
`image-set()`, `image()` or `src()` function (also with a vendor prefix
such as `-webkit-image-set()`) is a URL and is accepted only as a
`#fragment`. Inside such a URL function, at any depth, a function is
accepted only when it is one of the CSS functions inside a URL function
listed below (compared without regard to case and without a vendor
prefix); every other one, such as `var()`, `env()`, `if()`, `attr()` or a
custom `--name()` function, is rejected, because it can put a string URL
into the URL function that this check never sees
(`image-set(var(--u) 1x)` with `--u: "https://..."`). A `url(...)`, a
string or one of these functions that is not closed before the end of the
CSS text is rejected. The CSS of an attribute value is checked as the XML
parser reports it, after it has replaced each tab and line break with a
space; rule (h) makes sure an HTML parser reads the same text, because a
line break would end a CSS string there. Every attribute value includes the
value of every namespace declaration (`xmlns`, `xmlns:x`): an XML parser
does not report a declaration as an attribute, but an HTML parser reads it
as one, and CSS `attr()` can read its value, so
`<rect xmlns:u="url(https://...)" style="mask-image:attr(xmlns\:u type(*))"/>`
is rejected.

(d') An SVG `style` element holds text only: an element inside it, of any
namespace, is rejected (rule `style-child`). A browser reads the direct
text of the `style` element as one style sheet and joins the text around a
child element, so `@imp<style>x{}</style>ort` is an `@import`. Comments,
CDATA sections and processing instructions inside a `style` element are
accepted; the text around them is joined and checked as one style sheet.

(e) Processing instructions: a processing instruction (`<?target ...?>`)
outside the specmgr block is accepted only when its target is one of the
processing instruction targets below (the `plantuml` and `plantuml-src`
instructions PlantUML writes into its exports); every other one, an
`xml-stylesheet` instruction that loads a CSS style sheet or an XSL
transformation included, is rejected, before the root element and inside
it. An accepted one may not hold a `>`: an HTML parser ends the
instruction at the first `>`, so `<?plantuml ><script>...?>` runs the
script when the file is inlined. The XML declaration
(`<?xml version="1.0"?>`) is not a processing instruction. A processing
instruction inside the specmgr block is rejected by the block rule
(section 1).

(f) Comments: a comment whose text starts with `>` or `->` is rejected
(rule `comment`): an HTML parser ends `<!-->` and `<!--->` at once, so the
rest of the comment is markup when the file is inlined. An XML comment holds
no `--`, so in the SVG content every other comment ends at the same `-->`
under both parsers. Inside a `title`, `desc` or `foreignObject` element no
comment is accepted (rule (g)).

(g) HTML integration points: an HTML parser reads the content of an SVG
`title`, `desc` or `foreignObject` element as HTML (rule
`html-integration-point`), so such an element holds text only. Inside one,
at any depth, every element (with a start tag and an end tag or as an
empty-element tag `<g/>`, of any namespace), comment, CDATA section and
processing instruction is rejected. There an HTML parser reads a nested
`title` as text that ends at the first `</title>`, also one inside a
comment, so `<title>a<title><!-- </title><img ...> --></title></title>`
runs the `img` element's handler when the file is inlined; it ends a CDATA
section and a processing instruction at the first `>`, and it never closes
an empty-element tag. Text and character and entity references are
accepted: write `&lt;` for a `<` in a title (`<title>Flow &lt;of&gt;
orders</title>`), and put markup such as `tspan` into a `text` element
instead.

(h) Line breaks in attribute values: a literal tab, line feed or carriage
return inside any attribute value is rejected (rule
`attribute-line-break`), on every element, in every namespace, and also in
a namespace declaration (`xmlns`, `xmlns:x`). This is the general
consequence of how XML reads an attribute value: an XML parser replaces
each of these characters with a space before any check sees the value,
while an HTML parser keeps it, and in CSS a line break ends a string. So
`style="--x:'a<LF>;mask-image:url(https://...);'"` is one string to the
check, while an HTML page that inlines the file ends the string at the
line break and loads the `url()`. The check reads the raw start tag, so it
sees the characters as written. A character reference (`&#10;`) is not a
literal character; it stays in the value and is checked as written. The
one exception is the base64 payload of an accepted `data:image/...;base64,`
`href` (rule (c), which checks every `href`). Write the value on one line:
replace each tab and line break with a space, which is what an XML parser
reads anyway.

A URL with a control character is rejected everywhere (in an attribute
value it can only be written as a character reference such as `&#9;`; a
literal tab or line break is rejected by rule (h)), and so is a
network-path reference (one whose first two characters are each `/` or
`\`: `//`, `\\`, `/\` and `\/`); schemes are compared case-insensitively.

Known behaviour, not a finding: a `#fragment` URL in an image or font
context (`background-image:url(#a)`, `cursor:url(#a),auto`, an
`@font-face` `src:url(#a)`, `image-set("#a" 1x)`, `<image href="#a">`)
makes a browser request the document's own URL (for an inlined file, the
URL of the host page or of its `<base>`), never a URL the image's author
controls; `mask-image:url(#b)` requests nothing.

The two readings differ in these places, and each is closed by a rule or
changes no verdict:

- A literal tab or line break in an attribute value: rules (c) and (h).
- The content of `title`, `desc` and `foreignObject`, comments and
  processing instructions: rules (e), (f) and (g).
- A namespace prefix: an HTML parser maps only `xlink:` and `xml:` and
  ignores every other declaration: rules (a), (b) and (c).
- A namespace declaration: an HTML parser reads it as an ordinary
  attribute: rules (b), (c), (d) and (h).
- Content before and after the root element: rules (e) and (f) hold there
  too. The XML declaration is a bogus comment to an HTML parser, which ends
  it at the first `>`, and a well-formed XML declaration holds no `>`; a
  byte order mark becomes a text character of the HTML page. No verdict
  changes.
- Duplicate and case-varied attribute names: `href` and `HREF` are two
  attributes to XML, while an HTML parser lowercases every name and keeps
  the first one; every rule compares names without regard to case and
  checks every spelling, so the one an HTML parser keeps has been checked.
- NEL (U+0085) and LS (U+2028): line ends to an XML 1.1 parser, ordinary
  characters to the XML parser specmgr uses (also for
  `version="1.1"`) and to every browser, and no CSS line break; no verdict
  changes.
- A character reference from `&#x80;` to `&#x9F;` (see below).

The remaining risk, which no rule removes: an `attr()` outside a URL
function, a string in an `@font-face` `src` or in `@namespace`, and a
string in `-webkit-cross-fade()` are not checked as URLs (no browser was
found to load them). A viewer that follows neither the HTML parsing rules
nor CSS Syntax Level 3 is outside the profile. One known difference between
the two readings is left, because it changes no verdict: a character
reference from `&#x80;` to `&#x9F;` is a C1 control character to an XML
parser, while an HTML parser maps it to a Windows-1252 character (`&#x80;`
is `€`); under both readings it is a non-ASCII character that the URL
parser does not remove, that cannot be part of a URL scheme and that CSS
reads as part of a name, so the check and the inlined page classify the
value the same way.

The lists are the ones the parser reads (`svg/data/svg_allowlist.json`).

### Accepted SVG elements

- `svg`
- `g`
- `defs`
- `symbol`
- `use`
- `switch`
- `title`
- `desc`
- `metadata`
- `a`
- `image`
- `path`
- `rect`
- `circle`
- `ellipse`
- `line`
- `polyline`
- `polygon`
- `text`
- `tspan`
- `textPath`
- `linearGradient`
- `radialGradient`
- `stop`
- `pattern`
- `clipPath`
- `mask`
- `marker`
- `filter`
- `feBlend`
- `feColorMatrix`
- `feComponentTransfer`
- `feComposite`
- `feConvolveMatrix`
- `feDiffuseLighting`
- `feDisplacementMap`
- `feDistantLight`
- `feDropShadow`
- `feFlood`
- `feFuncA`
- `feFuncB`
- `feFuncG`
- `feFuncR`
- `feGaussianBlur`
- `feMerge`
- `feMergeNode`
- `feMorphology`
- `feOffset`
- `fePointLight`
- `feSpecularLighting`
- `feSpotLight`
- `feTile`
- `feTurbulence`
- `style`
- `view`

### Rejected attributes

- `src`
- `srcset`
- `poster`
- `data`
- `action`
- `formaction`
- `ping`
- `background`

### Link schemes on `a`

- `http`
- `https`
- `mailto`

### Raster types on `image`

- `png`
- `jpeg`
- `gif`
- `webp`

### Processing instruction targets

- `plantuml`
- `plantuml-src`

### CSS functions inside a URL function

- `url`
- `image-set`
- `image`
- `src`
- `type`
- `linear-gradient`
- `radial-gradient`
- `conic-gradient`
- `repeating-linear-gradient`
- `repeating-radial-gradient`
- `repeating-conic-gradient`

Every rejection names its cause, the line and the fix. The line is the line
of the text you submitted (for `update` in line-range mode and for `edit`,
of the resulting body), not of the text specmgr composes from it, and a
message is never cut inside its fix: a name or a URL of the image that is
too long is shortened in the message instead.

## 5. The text set

The similarity search (`find_related`, `find_similar_text`) and the
reference scan (`list_references`) read the root `title` text and the root
`desc` text of an `svg` document, and nothing else: labels inside the
drawing (`text` elements) and nested `title`/`desc` elements are not part
of it. To reference another artifact from an image, write the reference
(for example `REQ <uuid>`) into the root `desc`. A file that fails to parse
contributes the failed-to-parse marker only, never its raw text. Other
documents reference an image with the `SVG` tag (`SVG <uuid>`, one of the 15
reference tags; a `set` item may be an `SVG` bullet): the reference resolves
to the image's root `title` and its path, and the reference graph
(`specmgr://reference-graph`) draws the image with the `SVG` stereotype,
coloured `Plum`.

## 6. Location and language variants

Documents live in the uniform sharded per-language layout:
`docs/svg/<language>/<id[:2]>/<uuid>-<slug>.svg`, `en` included. There is
no other location and no drop zone: a file at a non-shard position under
`docs/svg/` is not listed, not found by id, and a layout violation for
`specmgr lint`; so is a file at a shard position whose name does not end
in `.svg` (a `wrong suffix` layout violation, never parsed), and a `.svg`
file at a shard position of a markdown domain. Every language variant has the same `id` and the same file
name as the EN source; its root `title` and `desc` are translated. A
language is valid for `svg` exactly when it is valid for the markdown
documents, although `svg` applies no heading mapping. `list_languages`
lists the language variants of an `svg` document. The structure of two
language variants of an image is not compared: `check_translation_drift`
reports staleness (the source's `updated` newer than the variant's) and an
`unparseable` finding for a side that fails to parse, never a `missing`,
`extra` or `reordered` finding. When translating an image, translate the
root `title`, the root `desc` and the visible text; never the specmgr
block, `id` attributes or the structure (`specmgr://i18n` section 5.3).

## 7. Recovery: a file whose block another tool removed

specmgr gives no guarantee that the block survives another tool's save. An
optimizer (for example `svgo` with its default settings) removes the
`metadata` element; another tool may rewrite or move it (harmless: the next
specmgr write puts it back into the canonical form). A file at a shard
position without a block is a document that fails to parse: `list_svg`
shows it as a failed row, `get_svg` returns a `ParseFailureResult`, and
`specmgr lint` fails it (with the pointer `/repair svg <id>`).

Check one case first: an error that names the field `version`
(`field 'version'`; a `'version'` only in pydantic's `input_value` echo of
the whole frontmatter, after an error of another field, does not count).
`version` is the schema version of the document type, not a revision.
Branch on the signature, never on `field 'version'` alone. An error that
carries `written with a newer schema version` may come from a newer
SpecMgr: stop and ask the user with the `question` tool whether a newer
SpecMgr wrote the file; a newer SpecMgr -- upgrade SpecMgr and change
nothing; a hand edit of the version -- set only the `version:` line to the
value the error names; unsure -- change nothing (`adopt_svg` refuses such
a block and writes nothing). An error that carries
`not a version in the schema history` (a wrong, blank or non-string value, or
`Found no version key` for a missing key) follows
`specmgr://schema-history/svg`. This is the one case where the block is
edited by hand: in the raw file, set or add only the `version:` line in
the block to the expected value the error names, change nothing else, and
check the file with `validate(type="svg", full=True)` until it passes; do
not call `adopt_svg`, so `status` and `classification` are kept. The
capped `validate` message can cut off later frontmatter errors (the
`version` error comes first and can hide them): fix the first reported
error,
call `validate` again, and repeat until it passes; never guess an
expected value from a cut-off message. If `validate` then names another
block defect, the recovery below applies to it.

For every other block defect, the recovery
is to import the file again: call `adopt_svg` with the file's own path and,
to keep the document's `id`, with the `id` from its file name
(`<uuid>-<slug>.svg`). The same holds for a block that is invalid (a block
that holds anything but the frontmatter, a frontmatter that does not
validate): never write or edit the block by hand (except the `version` case
above); `adopt_svg` with the `id`
writes a fresh block whenever the stored file does not parse, whatever the
defect, a body defect included (status `draft`, the type's schema
version, new `created`/`updated`, no `classification`). Note the `status`
and the
`classification` the stored block still shows before the call, and restore
them with `set_status` and `set_classification` afterwards -- the state
machine has no `draft -> final`, so `final` is restored in two steps,
`draft -> review` and then `review -> final`. Two cases are not imported again, because
`adopt_svg` rejects them like `create_svg`: a file with more than one block,
and a file in which another element carries `id="specmgr"`. Repair them in
the raw file -- remove the extra block (keep the one that holds this
document's frontmatter), or give the other element another `id` -- and
check the file with `validate(type="svg", full=True)` until it passes. The
`repair` prompt follows this route; a defect in the body is repaired in the
raw file the same way. The same call imports a
regenerated image for an existing document: the frontmatter, the id, the
path and the file name are kept, and the stored title is carried over when
the new file has no root `title`.
