# `biz.dfch.specmgr.qa.models.v2.body`

Question and Answer (QA) v2 body models: whole-section fields under a single H1.

Built on the generic `models.md` `MarkdownSection1`/`MarkdownSection2`/
`MarkdownSection2WithComment`/`MarkdownSection3`/`MarkdownSection3WithComment`
engine, applying a "one class per heading" shape, with
`questions: list[QaQuestionAnswer] | None` letting many adjacent Q&A pairs
(no heading of their own) appear directly one after another inside a single
category section. `Qa` is the top-level H1 container:

```
# {H1 title}                                   Qa (free-form title)

## General                                     general: General
### Introduction                                introduction: Introduction
<!-- optional comment -->
{any markdown}
### Raw Requirements                            raw_requirements: RawRequirements
{opaque raw text}

## Elicitation Context                          elicitation_context: ElicitationContext
<!-- optional comment -->                       questions: list[QaQuestionAnswer] | None
> **<d>.<NNNN>**: {question}
{opaque answer prose}
...

## Functional Suitability                       functional_suitability: FunctionalSuitability
<!-- optional comment -->                       questions: list[QaQuestionAnswer] | None
> **<d>.<NNNN>**: {question}
{opaque answer prose}
...

## Performance Efficiency                        performance_efficiency: PerformanceEfficiency
## Compatibility                                 compatibility: Compatibility
## Interaction Capability                        interaction_capability: InteractionCapability
## Reliability                                   reliability: Reliability
## Security                                      security: Security
## Maintainability                               maintainability: Maintainability
## Flexibility                                   flexibility: Flexibility
## Safety                                        safety: Safety

## More Information                             more_information: MoreInformation | None
{opaque raw text}
```

Field declaration order on `Qa` enforces markdown order (title -> `general`
-> `elicitation_context` -> the 9 ISO/IEC 25010:2023 characteristics, in
their canonical order -> `more_information`), since `models.md`'s
`MarkdownStr.from_text` distributes text among declared fields in that same
order.

**`## Elicitation Context` is a 10th `_QaCategory`-shaped section, not one of
the 9 ISO/IEC 25010:2023 characteristics** -- it will not appear in, and is
not derived from, the `specmgr://iso25010` resource; it is QA-schema-
specific. It sits between `General` and `FunctionalSuitability` in both
markdown document order and `Qa`'s field declaration order.

**The 10 `_QaCategory`-shaped classes (`ElicitationContext`,
`FunctionalSuitability`, ..., `Safety`) share one private intermediate base,
`_QaCategory`**, declaring `questions` once, rather than each independently
redeclaring it (see the feature README's Design Notes for the
empirically-verified rationale: each final subclass's own `__name__`, not
`_QaCategory`'s, is what `@markdown`'s inherited `_metadata` and the
implicit `AliasType.SPACE_SEPARATED` alias derivation key off, so sharing
the base does not risk any heading-detection ambiguity between the
siblings).

## Classes

### `Compatibility`

`## Compatibility` -- one of the 9 ISO/IEC 25010:2023 quality characteristics. Always present.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `ElicitationContext`

`## Elicitation Context` -- a 10th `_QaCategory`-shaped section. Always present.

Not one of the 9 ISO/IEC 25010:2023 characteristics -- it does not
appear in, and is not derived from, the `specmgr://iso25010` resource;
it is QA-schema-specific. Positioned between `General` and
`FunctionalSuitability` in both markdown document order and `Qa`'s field
declaration order.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `Flexibility`

`## Flexibility` -- one of the 9 ISO/IEC 25010:2023 quality characteristics. Always present.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `FunctionalSuitability`

`## Functional Suitability` -- one of the 9 ISO/IEC 25010:2023 quality characteristics. Always present.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `General`

`## General` -- introductory framing for the interview. Mandatory (always present).

`comment` is inherited from `MarkdownSection2WithComment` -- not
redeclared here.

Parameters
----------
introduction:
    `### Introduction`. Mandatory.
raw_requirements:
    `### Raw Requirements`. Mandatory.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection2WithComment'`
  Enforce the >=1-other-field constraint, then defer to `MarkdownSection2.from_text`.

- `get_extent(text: 'str') -> 'int'`
  Enforce the >=1-other-field constraint, then defer to `MarkdownSection2.get_extent`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection2WithComment'`
  Enforce the >=1-other-field constraint, then defer to `MarkdownSection2.from_text`.

- `get_extent(text: 'str') -> 'int'`
  Enforce the >=1-other-field constraint, then defer to `MarkdownSection2.get_extent`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `InteractionCapability`

`## Interaction Capability` -- one of the 9 ISO/IEC 25010:2023 quality characteristics. Always present.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `Introduction`

`### Introduction` under `## General` -- free-form prose framing the interview. Mandatory.

`comment` is inherited from `MarkdownSection3WithComment` -- not redeclared
here, per this project's established "inherit rather than redeclare"
idiom (see e.g. TSK's `Task`, REQ's `Level`/`Priority`).

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection3WithComment'`
  Enforce the >=1-other-field constraint, then defer to `MarkdownSection3.from_text`.

- `get_extent(text: 'str') -> 'int'`
  Enforce the >=1-other-field constraint, then defer to `MarkdownSection3.get_extent`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection3WithComment'`
  Enforce the >=1-other-field constraint, then defer to `MarkdownSection3.from_text`.

- `get_extent(text: 'str') -> 'int'`
  Enforce the >=1-other-field constraint, then defer to `MarkdownSection3.get_extent`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `IntroductionBody`

`Introduction.body`'s opaque markdown blob -- any markdown content, not just plain paragraphs.

Leaf class (no declared fields) applying no `@markdown` type/tag
restriction of its own -- unlike `MarkdownParagraph`/`MarkdownSection*`/
`MarkdownComment`. Because of that, `get_extent`/`from_text` fall back to
the unmodified `MarkdownStr` base implementation, which simply consumes
everything remaining in the given text regardless of its shape. Since
this field is always declared last (and alone, besides `comment`) on
`Introduction`, "everything remaining" is exactly correct -- no custom
stop-condition override is needed.

Adds a `text` computed property (mirroring `QaAnswer.text`) so this
otherwise-private `_value` is reachable through
`model_dump()`/`model_dump_json()`.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownStr'`
  Create an instance from markdown text, splitting `text` among nested fields.

  If `cls` declares no nested `MarkdownStr` fields, `text` is stored verbatim
  in `_value` (leaf case).

  Otherwise `text` is split into one block per declared field, in
  declaration order. Each block's length is determined by calling that
  field's own `get_extent` on the not-yet-consumed remainder of `text` --
  this lets each field type decide its own boundary (e.g.
  `MarkdownSection.get_extent` stops at the next sibling/ancestor
  heading, while the base `MarkdownStr.get_extent` consumes everything
  remaining).

  The not-yet-consumed remainder is tracked as a string (`remaining_text`),
  re-normalized after every field is sliced off (by
  `consume_leading_lines`, which normalizes the rest by line operations
  that reproduce an `mdformat` render, see its docstring), rather than
  as a line-index `cursor` into the original `text`. A raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed to be `mdformat`-compliant (e.g. it can start with a blank
  line that `mdformat` would strip), which is exactly what `get_extent`
  requires of its input -- so `remaining_text` is kept compliant by
  construction on every iteration instead of being handed to the next
  field's `get_extent` unnormalized. The step that slices a consumed
  scalar field off `remaining_text` goes through
  `consume_leading_lines`, and the running offset of the next field is
  advanced by the line count that step actually consumed (the
  before/after line-count delta, which includes the blank separator
  line the re-normalization removes), never by the field's own
  `get_extent` (feat-253). A list field's items are sliced off the
  same way inside `process_list_field`, and this method advances the
  offset by the before/after delta of the whole list, which equals the
  sum of those per-item counts. The per-item slice that builds an
  item's own text in `process_list_field` (its first `get_extent`
  lines) does not use the helper and does not move the offset.

  A field declared `Optional[X]`/`X | None` (see `_unwrap_optional`) is
  allowed a `0` extent: `process_field` reports it as `(0, None)`
  instead of raising, that field is left unset (pydantic default, i.e.
  `None`) rather than added to `kwargs`, `remaining_text` is left
  untouched (nothing was consumed), and the loop simply continues to
  the next declared field.

  A field declared `list[X]`/`list[X] | None` (see `_unwrap_list`) is
  handled by `process_list_field` instead of `process_field`: it
  repeatedly matches `X` against the not-yet-consumed remainder, once
  per item, until `X.get_extent` finds no further extent. The `list[X]`
  vs. `list[X] | None` distinction plays exactly the same role as it
  does for a scalar field -- a mandatory `list[X]` requires at least
  one matched item (else `process_list_field` raises), while
  `list[X] | None` allows zero items (the field is left `None`); once
  the first item is found, every subsequent item is implicitly
  optional regardless of which of the two was declared.

  Args:
      text: the markdown text to parse.
      _path: this instance's own document-relative path (REQ-001),
          already including its own label as chosen by the caller
          (`process_field`/`process_list_field`'s `_field_label`) --
          `""` at the very root, in which case `cls.__name__` is used
          instead (e.g. `"Task"` for a top-level `Task.from_text(...)`
          call made directly by a domain parser).
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized (see
          `not_in_mdformat_message`), `text` contains raw HTML
          (REQ-005, see `parse`), a mandatory field/list field found
          no match (see `_no_match_message`), or the declared fields
          did not consume all of `text` (see `_leftover_text_message`).

- `get_extent(text: 'str') -> 'int'`
  Return the extent of the markdown token stream parsed from `text`, as a line count.

  The result is a count, not a 0-based line index, matching Python's own
  slicing/`len()`/`range()` convention: `text.splitlines()[:get_extent(text)]`
  yields exactly the lines covered by the extent. This also keeps `0`
  unambiguous as "no extent" -- a single-line extent returns `1`, never
  colliding with the no-extent sentinel the way a 0-based last-line-index
  would.

  NOTE that `text` must already be formatted with `mdformat`.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: no extend found.
      int > 0: the number of lines, from the start of `text`, covered by
          the extent. Equivalent to the highest `token.map[1]` across all
          tokens with a 2-element `.map` (`token.map[1]` is already the
          exclusive-end line bound, so it doubles as a line count since
          every extent starts at line 0).

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownStr'`
  Create an instance from markdown text, splitting `text` among nested fields.

  If `cls` declares no nested `MarkdownStr` fields, `text` is stored verbatim
  in `_value` (leaf case).

  Otherwise `text` is split into one block per declared field, in
  declaration order. Each block's length is determined by calling that
  field's own `get_extent` on the not-yet-consumed remainder of `text` --
  this lets each field type decide its own boundary (e.g.
  `MarkdownSection.get_extent` stops at the next sibling/ancestor
  heading, while the base `MarkdownStr.get_extent` consumes everything
  remaining).

  The not-yet-consumed remainder is tracked as a string (`remaining_text`),
  re-normalized after every field is sliced off (by
  `consume_leading_lines`, which normalizes the rest by line operations
  that reproduce an `mdformat` render, see its docstring), rather than
  as a line-index `cursor` into the original `text`. A raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed to be `mdformat`-compliant (e.g. it can start with a blank
  line that `mdformat` would strip), which is exactly what `get_extent`
  requires of its input -- so `remaining_text` is kept compliant by
  construction on every iteration instead of being handed to the next
  field's `get_extent` unnormalized. The step that slices a consumed
  scalar field off `remaining_text` goes through
  `consume_leading_lines`, and the running offset of the next field is
  advanced by the line count that step actually consumed (the
  before/after line-count delta, which includes the blank separator
  line the re-normalization removes), never by the field's own
  `get_extent` (feat-253). A list field's items are sliced off the
  same way inside `process_list_field`, and this method advances the
  offset by the before/after delta of the whole list, which equals the
  sum of those per-item counts. The per-item slice that builds an
  item's own text in `process_list_field` (its first `get_extent`
  lines) does not use the helper and does not move the offset.

  A field declared `Optional[X]`/`X | None` (see `_unwrap_optional`) is
  allowed a `0` extent: `process_field` reports it as `(0, None)`
  instead of raising, that field is left unset (pydantic default, i.e.
  `None`) rather than added to `kwargs`, `remaining_text` is left
  untouched (nothing was consumed), and the loop simply continues to
  the next declared field.

  A field declared `list[X]`/`list[X] | None` (see `_unwrap_list`) is
  handled by `process_list_field` instead of `process_field`: it
  repeatedly matches `X` against the not-yet-consumed remainder, once
  per item, until `X.get_extent` finds no further extent. The `list[X]`
  vs. `list[X] | None` distinction plays exactly the same role as it
  does for a scalar field -- a mandatory `list[X]` requires at least
  one matched item (else `process_list_field` raises), while
  `list[X] | None` allows zero items (the field is left `None`); once
  the first item is found, every subsequent item is implicitly
  optional regardless of which of the two was declared.

  Args:
      text: the markdown text to parse.
      _path: this instance's own document-relative path (REQ-001),
          already including its own label as chosen by the caller
          (`process_field`/`process_list_field`'s `_field_label`) --
          `""` at the very root, in which case `cls.__name__` is used
          instead (e.g. `"Task"` for a top-level `Task.from_text(...)`
          call made directly by a domain parser).
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized (see
          `not_in_mdformat_message`), `text` contains raw HTML
          (REQ-005, see `parse`), a mandatory field/list field found
          no match (see `_no_match_message`), or the declared fields
          did not consume all of `text` (see `_leftover_text_message`).

- `get_extent(text: 'str') -> 'int'`
  Return the extent of the markdown token stream parsed from `text`, as a line count.

  The result is a count, not a 0-based line index, matching Python's own
  slicing/`len()`/`range()` convention: `text.splitlines()[:get_extent(text)]`
  yields exactly the lines covered by the extent. This also keeps `0`
  unambiguous as "no extent" -- a single-line extent returns `1`, never
  colliding with the no-extent sentinel the way a 0-based last-line-index
  would.

  NOTE that `text` must already be formatted with `mdformat`.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: no extend found.
      int > 0: the number of lines, from the start of `text`, covered by
          the extent. Equivalent to the highest `token.map[1]` across all
          tokens with a 2-element `.map` (`token.map[1]` is already the
          exclusive-end line bound, so it doubles as a line count since
          every extent starts at line 0).

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `Maintainability`

`## Maintainability` -- one of the 9 ISO/IEC 25010:2023 quality characteristics. Always present.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `MoreInformation`

`## More Information` -- free-form optional supplementary text, no fixed format. Optional.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `PerformanceEfficiency`

`## Performance Efficiency` -- one of the 9 ISO/IEC 25010:2023 quality characteristics. Always present.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `Qa`

The `qa` body: a single H1 section with the fields below.

The H1 heading text is free-form.

Parameters
----------
general:
    `## General`. Mandatory (always present).
elicitation_context:
    `## Elicitation Context`. Mandatory (always present; `questions` may be empty).
functional_suitability:
    `## Functional Suitability`. Mandatory (always present; `questions` may be empty).
performance_efficiency:
    `## Performance Efficiency`. Mandatory (always present; `questions` may be empty).
compatibility:
    `## Compatibility`. Mandatory (always present; `questions` may be empty).
interaction_capability:
    `## Interaction Capability`. Mandatory (always present; `questions` may be empty).
reliability:
    `## Reliability`. Mandatory (always present; `questions` may be empty).
security:
    `## Security`. Mandatory (always present; `questions` may be empty).
maintainability:
    `## Maintainability`. Mandatory (always present; `questions` may be empty).
flexibility:
    `## Flexibility`. Mandatory (always present; `questions` may be empty).
safety:
    `## Safety`. Mandatory (always present; `questions` may be empty).
more_information:
    `## More Information`. Optional.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `RawRequirements`

`### Raw Requirements` under `## General` -- free-form, pre-existing raw requirement notes.

Leaf class (no declared fields), mirroring `MoreInformation`/`Notes`:
captures whatever markdown text follows the heading verbatim, with no
further structure imposed.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `Reliability`

`## Reliability` -- one of the 9 ISO/IEC 25010:2023 quality characteristics. Always present.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `Safety`

`## Safety` -- one of the 9 ISO/IEC 25010:2023 quality characteristics. Always present.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `Security`

`## Security` -- one of the 9 ISO/IEC 25010:2023 quality characteristics. Always present.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`


### `_QaCategory`

Private, non-instantiable-in-practice intermediate base for the 10 `_QaCategory`-shaped H2 sections.

Declares `questions` exactly once; each final subclass below relies on
the implicit `AliasType.SPACE_SEPARATED` derivation of its own class name
(e.g. `FunctionalSuitability` -> ``"Functional Suitability"``) for its
heading match, with no field redeclaration and no per-subclass
`@alias`/`@markdown` re-application needed -- `@markdown`'s
`heading_open`/`h2` metadata and `_get_field_names()`'s field
introspection are both inherited correctly through this extra level
(empirically verified; see the feature README's Design Notes for the
"dynamic, not hardcoded" heading-level stop-condition rationale).

Applies no `@markdown` decorator of its own: it inherits
`_metadata = {"type": "heading_open", "tag": "h2"}` from
`MarkdownSection2` through ordinary Python class-attribute inheritance.

**Methods:**

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

- `construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

- `copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  Returns a copy of the model.

  !!! warning "Deprecated"
      This method is now deprecated; use `model_copy` instead.

  If you need `include` or `exclude`, use:

  ```python {test="skip" lint="skip"}
  data = self.model_dump(include=include, exclude=exclude, round_trip=True)
  data = {**data, **(update or {})}
  copied = self.model_validate(data)
  ```

  Args:
      include: Optional set or mapping specifying which fields to include in the copied model.
      exclude: Optional set or mapping specifying which fields to exclude in the copied model.
      update: Optional dictionary of field-value pairs to override field values in the copied model.
      deep: If True, the values of fields that are Pydantic models will be deep-copied.

  Returns:
      A copy of the model with included, excluded and updated fields as specified.

- `dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `from_orm(obj: 'Any') -> 'Self'`

- `from_text(text: 'str', *, _path: 'str' = '', _offset: 'int' = 0) -> 'MarkdownSection'`
  Create an instance from markdown text starting with this class's own heading.

  Validates that `text` starts with the heading triple
  (`heading_open`/`inline`/`heading_close`) declared by the `@markdown`
  decorator's metadata (`type`/`tag`), then that the heading's actual
  text satisfies `cls`'s effective `@alias` (`match_alias`) -- either
  the one explicitly declared, or, absent one, the implicit
  `AliasType.SPACE_SEPARATED` derivation of `cls.__name__` (see
  `match_alias`).

  If `cls` declares no nested `MarkdownStr` fields (leaf case), nothing
  else will ever retain this section's body text, so `_value` is set to
  the complete extent `from_text` received (heading and body verbatim),
  exactly like the base `MarkdownStr.from_text` leaf case.

  Otherwise the heading's own line span is stripped off `text` and the
  remainder ("body") is delegated to `MarkdownStr.from_text` (via
  `super()`) for the actual recursive field population, at an offset
  advanced by the line count actually consumed (the heading plus the
  blank separator line the re-normalization removes -- see
  `consume_leading_lines`) -- each child field recursively captures
  its own full extent this same way, all the way down to whichever
  leaf(ves) ultimately hold the body text. Since the body is therefore
  already fully represented by the nested fields, this section's own
  `_value` only needs the heading's inline content (the `inline`
  token's text, e.g. `"Characteristic Information"`) so that
  `__str__` can re-emit the original heading line without duplicating
  what the children already carry.

  Args:
      text: the markdown text to parse.
      _path: this section's own document-relative path (REQ-001) as
          chosen by the caller -- `""` at the very root, in which case
          `cls.__name__` is used instead (see
          `MarkdownStr.from_text`'s own `_path` docs).
      _offset: the 0-based line at which `text` (this section's own
          heading) starts, relative to the root document's own
          `mdformat`-normalized body (REQ-002) -- `0` at the root.

  Raises:
      AssertionError: `text` is not `mdformat`-normalized, does not
          start with this class's own heading triple, or that
          heading's own text does not satisfy `cls`'s effective
          `@alias` (see `_alias_mismatch_message`) -- or any of the
          structural errors `MarkdownStr.from_text` itself may raise
          while populating this section's own declared fields.

- `get_extent(text: 'str') -> 'int'`
  Return the extent of this heading section, as a line count.

  Overrides `MarkdownStr.get_extent` for heading-based sections. A
  level-N heading section's extent spans from its own `heading_open`
  token through every subsequent token, up to (but excluding) the
  next heading whose level is `<= N` -- i.e. a sibling or ancestor
  heading. Deeper headings (level > N, nested subsections) do not end
  the extent. If no such heading follows, the extent reaches the end
  of `text`.

  If `cls`'s `@markdown` metadata declares an `end_marker` (a
  `MarkdownStr` subclass, e.g. `MarkdownBlockQuote`), an occurrence of
  that class's own `type`/`tag` also stops the scan, alongside the
  heading-level check above -- but only when it occurs at nesting
  depth 0 relative to this section's own body, i.e. it is not itself
  nested inside some other block construct (a list item, another
  block quote, ...) that legitimately belongs to this section's own
  content. A depth counter is maintained across *every* token in the
  stream (incremented/decremented by that token's own `Token.nesting`,
  not just tokens matching the `end_marker`'s type), since any
  intervening open/close pair -- not only the `end_marker`'s own --
  shifts what "depth 0" means for everything that follows it; a token
  is considered "at depth 0" when the running depth *going into* it
  (before applying its own nesting delta) is 0, mirroring how the
  heading check above already treats a stopping heading's own line as
  outside the extent.

  There is only an extent at all if the *first* token parsed from
  `text` is a `heading_open` matching this class's own tag (from the
  `@markdown` decorator's metadata) *and* that heading's own text
  satisfies `cls`'s effective `@alias` (`match_alias`, the same check
  `from_text` itself makes) -- otherwise this returns `0`, same as the
  "no extent" case in the base class. This alias check is what lets
  `process_field`'s optional-field handling correctly treat a
  same-level-but-differently-named heading (e.g. an absent optional
  `Notes` immediately followed by a sibling `Assumptions` heading) as
  "this field is absent", instead of matching the wrong heading's
  extent and then failing deeper inside `from_text`'s own alias
  assertion.

  Args:
      text: Markdown source, pre-formatted with `mdformat`.

  Returns:
      0: `text` does not start with this class's own heading, or that
          heading's text does not satisfy `cls`'s `@alias` (no extent).
      int > 0: line count (see `MarkdownStr.get_extent`) covered by this
          heading and its nested content, stopping before the next
          sibling/ancestor heading, the next depth-0 `end_marker`
          occurrence (if declared), or at the end of `text`.

- `json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'`

- `model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`
  Creates a new instance of the `Model` class with validated data.

  Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
  Default values are respected, but no other validation is performed.

  !!! note
      `model_construct()` generally respects the `model_config.extra` setting on the provided model.
      That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
      and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
      Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
      an error if extra values are passed, but they will be ignored.

  Args:
      _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
          this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
          Otherwise, the field names from the `values` argument will be used.
      values: Trusted or pre-validated data dictionary.

  Returns:
      A new instance of the `Model` class with validated data.

- `model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`
  !!! abstract "Usage Documentation"
      [`model_copy`](../concepts/models.md#model-copy)

  Returns a copy of the model.

  !!! note
      The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
      might have unexpected side effects if you store anything in it, on top of the model
      fields (e.g. the value of [cached properties][functools.cached_property]).

  Args:
      update: Values to change/add in the new model. Note: the data is not validated
          before creating the new model. You should trust this data.
      deep: Set to `True` to make a deep copy of the model.

  Returns:
      New model instance.

- `model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'dict[str, Any]'`
  !!! abstract "Usage Documentation"
      [`model_dump`](../concepts/serialization.md#python-mode)

  Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

  Args:
      mode: The mode in which `to_python` should run.
          If mode is 'json', the output will only contain JSON serializable types.
          If mode is 'python', the output may contain non-JSON-serializable Python objects.
      include: A set of fields to include in the output.
      exclude: A set of fields to exclude from the output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to use the field's alias in the dictionary key if defined.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A dictionary representation of the model.

- `model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`
  !!! abstract "Usage Documentation"
      [`model_dump_json`](../concepts/serialization.md#json-mode)

  Generates a JSON representation of the model using Pydantic's `to_json` method.

  Args:
      indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
      ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
          If `False` (the default), these characters will be output as-is.
      include: Field(s) to include in the JSON output.
      exclude: Field(s) to exclude from the JSON output.
      context: Additional context to pass to the serializer.
      by_alias: Whether to serialize using field aliases.
      exclude_unset: Whether to exclude fields that have not been explicitly set.
      exclude_defaults: Whether to exclude fields that are set to their default value.
      exclude_none: Whether to exclude fields that have a value of `None`.
      exclude_computed_fields: Whether to exclude computed fields.
          While this can be useful for round-tripping, it is usually recommended to use the dedicated
          `round_trip` parameter instead.
      round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
      warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
          "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
      fallback: A function to call when an unknown value is encountered. If not provided,
          a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError] error is raised.
      serialize_as_any: Whether to serialize fields with duck-typing serialization behavior.
      polymorphic_serialization: Whether to use model and dataclass polymorphic serialization for this call.

  Returns:
      A JSON string representation of the model.

- `model_json_schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'dict[str, Any]'`
  Generates a JSON schema for a model class.

  Args:
      by_alias: Whether to use attribute aliases or not.
      ref_template: The reference template.
      union_format: The format to use when combining schemas from unions together. Can be one of:

          - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
          keyword to combine schemas (the default).
          - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
          keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
          type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
          `any_of`.
      schema_generator: To override the logic used to generate the JSON schema, as a subclass of
          `GenerateJsonSchema` with your desired modifications
      mode: The mode in which to generate the schema.

  Returns:
      The JSON schema for the given model class.

- `model_parametrized_name(params: 'tuple[type[Any], ...]') -> 'str'`
  Compute the class name for parametrizations of generic classes.

  This method can be overridden to achieve a custom naming scheme for generic BaseModels.

  Args:
      params: Tuple of types of the class. Given a generic class
          `Model` with 2 type variables and a concrete model `Model[str, int]`,
          the value `(str, int)` would be passed to `params`.

  Returns:
      String representing the new class where `params` are passed to `cls` as type variables.

  Raises:
      TypeError: Raised when trying to generate concrete names for non-generic models.

- `model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`
  This function is meant to behave like a BaseModel method to initialize private attributes.

  It takes context as an argument since that's what pydantic-core passes when calling it.

  Args:
      self: The BaseModel instance.
      context: The context.

- `model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`
  Try to rebuild the pydantic-core schema for the model.

  This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
  the initial attempt to build the schema, and automatic rebuilding fails.

  Args:
      force: Whether to force the rebuilding of the model schema, defaults to `False`.
      raise_errors: Whether to raise errors, defaults to `True`.
      _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
      _types_namespace: The types namespace, defaults to `None`.

  Returns:
      Returns `None` if the schema is already "complete" and rebuilding was not required.
      If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.

- `model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate a pydantic model instance.

  Args:
      obj: The object to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      from_attributes: Whether to extract data from object attributes.
      context: Additional context to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Raises:
      ValidationError: If the object could not be validated.

  Returns:
      The validated model instance.

- `model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  !!! abstract "Usage Documentation"
      [JSON Parsing](../concepts/json.md#json-parsing)

  Validate the given JSON data against the Pydantic model.

  Args:
      json_data: The JSON data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

  Raises:
      ValidationError: If `json_data` is not a JSON string or the object could not be validated.

- `model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`
  Validate the given object with string data against the Pydantic model.

  Args:
      obj: The object containing string data to validate.
      strict: Whether to enforce types strictly.
      extra: Whether to ignore, allow, or forbid extra data during model validation.
          See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
      context: Extra variables to pass to the validator.
      by_alias: Whether to use the field's alias when validating against the provided input data.
      by_name: Whether to use the field's name when validating against the provided input data.

  Returns:
      The validated Pydantic model.

- `parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `parse_obj(obj: 'Any') -> 'Self'`

- `parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `process_field(name: 'str', type_: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[int, MarkdownStr | None]'`
  Resolve one nested field's extent and parsed instance from `text`.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      type_: the field's declared `MarkdownStr` subclass.
      text: the not-yet-consumed remainder of the parent's markdown text;
          the field is assumed to start at the very first line of `text`.
      optional: whether the field is declared `Optional[type_]`/
          `type_ | None`. When `True` and `type_.get_extent(text)` finds
          no extent, this is not an error: the field is simply absent
          from `text` (e.g. an optional section whose heading doesn't
          appear next), and `(0, None)` is returned so the caller can
          move on to the next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
          Threaded down into `type_.from_text` (with this field's own
          label appended) so nested errors keep naming their real
          location instead of a bare class name.
      _offset: the 0-based line at which `text` starts, relative to the
          root document's own `mdformat`-normalized body (REQ-002) --
          `0` at the root.

  Returns:
      A `(extent, instance)` pair: `extent` is the number of leading
      lines of `text` this field consumes (see `MarkdownStr.get_extent`),
      and `instance` is the field's value, parsed via
      `type_.from_text` on exactly those `extent` leading lines -- or
      `(0, None)` for an absent optional field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and `type_.get_extent(text)`
          finds no extent -- see `_no_match_message`.

- `process_list_field(name: 'str', item_type: 'type[MarkdownStr]', text: 'str', *, optional: 'bool' = False, _path: 'str' = '', _offset: 'int' = 0) -> 'tuple[str, list[MarkdownStr] | None]'`
  Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

  Repeats `process_field`'s single-item extent/slice/parse step against
  a local `remaining_text`, once per matched item, re-normalizing it
  with `consume_leading_lines` after every item consumed -- same
  reasoning as `from_text`'s own `remaining_text` handling: a raw
  substring of an already-`mdformat`-compliant document is not itself
  guaranteed `mdformat`-compliant (e.g. it can start with a blank line
  separating two items, which `mdformat` would strip). The loop stops
  as soon as `item_type.get_extent` finds no further extent.

  Unlike `process_field`, this does **not** return a single combined
  line-count `extent` for the caller to slice `text` with. Doing so
  would silently miscount: every intermediate re-normalization
  (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
  items) that never show up in any individual item's own `get_extent`
  result, so a caller-side `text.splitlines()[extent:]` computed from a
  *summed* extent would not line up with `text`'s original line
  numbering (exactly the class of bug `from_text` itself already moved
  away from a line-index `cursor` to avoid). Returning the
  already-fully-reduced `remaining_text` string sidesteps this by
  construction, the same way `from_text` tracks its own state.

  The *first* item follows the same `optional` contract as
  `process_field`: no item found there is an absence, which is an
  error for a mandatory `list[X]` field, or `(text, None)` (untouched)
  for an optional `list[X] | None` field. Every *subsequent* item is
  implicitly optional -- no further item found there simply ends the
  list, with no `Optional[X]` needed on `item_type` itself.

  Args:
      name: the field's attribute name (used to build the document-
          relative path -- see `_field_label` -- and, on failure, the
          error message).
      item_type: the field's declared `MarkdownStr` subclass (the `X`
          in `list[X]`/`list[X] | None`).
      text: the not-yet-consumed remainder of the parent's markdown
          text; the first item, if any, is assumed to start at the very
          first line of `text`.
      optional: whether the field is declared `list[X] | None`. When
          `True` and no item at all is found, this is not an error:
          `(text, None)` is returned so the caller can move on to the
          next field without consuming any of `text`.
      _path: the calling container's own document-relative path
          (REQ-001) -- `""` at the root. Every matched item's own path
          is `_child_path(_path, _field_label(name, item_type))` (the
          item's own type identity when it has one, else `name`),
          threaded into each item's `from_text` call.
      _offset: the 0-based line at which `text` starts, relative to
          the root document's own `mdformat`-normalized body
          (REQ-002) -- `0` at the root. Each matched item's own
          `_offset` is tracked by measuring the actual line-count
          delta of `remaining_text` before/after that item is
          consumed (`consume_leading_lines`, not a summed
          `get_extent`), so per-item blank-line elision from
          re-normalization (see this docstring's own discussion
          above) never desynchronizes the running offset.

  Returns:
      A `(remaining_text, items)` pair: `remaining_text` is `text` with
      every matched item (and any separating blank lines) removed and
      re-normalized via `consume_leading_lines`, ready to be handed directly
      to the next declared field -- and `items` is the non-empty list
      of parsed instances, or `(text, None)` for an absent optional
      field (see `optional` above).

  Raises:
      AssertionError: `optional` is `False` and zero items are matched
          at all -- see `_no_match_message`.

- `schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'`

- `schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `update_forward_refs(**localns: 'Any') -> 'None'`

- `validate(value: 'Any') -> 'Self'`

