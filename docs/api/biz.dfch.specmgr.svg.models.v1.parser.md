# `biz.dfch.specmgr.svg.models.v1.parser`

Parse the text of an ``svg`` file into an :class:`SvgDocument` (feat-275-svg Phase 100).

``parse_svg`` is the single text-to-model parse boundary of the domain. Like every markdown
parser it never sees the file name and has no ``language`` parameter (``svg`` applies no heading
mapping). It runs these steps, and the first failure wins:

1. The raw-text pre-check (``_precheck``): UTF-8, the size, no DOCTYPE and no entity, the
   declared encoding. No XML is parsed before it passes.
2. The XML parse and the root form (``_block.locate_bytes``).
3. The security profile (``_security``).
4. The specmgr block (``_block.single_block``): exactly one, an SVG ``metadata`` element,
   character data only, within the size limits. A file without a block is not adopted.
5. The frontmatter in the block (``SvgFrontmatter``).
6. The root ``title``: present and not empty.

Failure channels (the three the shared code catches, nothing else):

- :class:`SvgParseError` (an ``AssertionError``) and its subclasses for steps 1 to 4 and 6.
- ``yaml.YAMLError`` for malformed frontmatter YAML and ``pydantic.ValidationError`` for a
  frontmatter value that fails validation (step 5). Both are enriched by the shared
  ``parse_frontmatter``, and their line references are file lines: the frontmatter text is
  handed over with as many leading line breaks as there are file lines before it.

## Functions

### `_parse_block_frontmatter(block: '_Element') -> 'SvgFrontmatter'`

Parse the character data of the specmgr block into :class:`SvgFrontmatter`.

The text must be the ``---`` delimited YAML frontmatter and nothing else. It is handed to
the shared ``parse_frontmatter`` behind as many line breaks as there are file lines before
it, so the line references of both frontmatter error channels are file lines.


### `_require_title(located: 'Located') -> 'str'`

Return the artifact title, or raise when the root ``title`` is missing or empty (REQ-008).


### `_stringify_metadata(metadata: 'dict[str, object]') -> 'dict[str, object]'`

Coerce YAML-native scalar types back to ``str`` (or ``None``).

Mirrors the same helper of every markdown parser (e.g. ``set/models/v1/parser.py``): an
unquoted timestamp arrives as a ``datetime`` and is normalized to the ``T``-canonical form
with three millisecond digits; every other non-``str`` value is stringified, so the
frontmatter's own validators see and reject a wrong shape with an actionable message.


### `parse_svg(text: 'str') -> 'SvgDocument'`

Parse the complete text of an ``svg`` file into an :class:`SvgDocument`.

Parameters
----------
text:
    The complete file content, exactly as read from disk (or submitted by a tool call that
    never wrote it to disk).

Returns
-------
SvgDocument
    The frontmatter, the title, the ``desc`` and the text set. The body is not part of the
    model.

Raises
------
SvgParseError
    The text is not in the accepted input form, violates the security profile, has no
    specmgr block (:class:`SvgNotAdoptedError`) or a block that is not accepted, or has
    no root ``title``. An ``AssertionError`` subclass.
yaml.YAMLError
    The frontmatter in the block is not valid YAML.
pydantic.ValidationError
    A frontmatter value fails validation.

