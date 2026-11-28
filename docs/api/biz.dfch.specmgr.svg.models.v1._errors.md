# `biz.dfch.specmgr.svg.models.v1._errors`

The failure exceptions of the ``svg`` parser (feat-275-svg Phase 100).

The shared failure channels (``_CAUGHT_EXCEPTIONS`` in ``general/models/validate_result.py``, the
``DocCache`` failure caching, the ``list_<d>`` failed rows) catch ``AssertionError``,
``pydantic.ValidationError`` and ``yaml.YAMLError``. They are not changed for ``svg``. Instead,
every failure of the ``svg`` parser that is not a frontmatter error is raised as a subclass of one
:class:`SvgParseError`, which is an ``AssertionError``.

``DocCache`` re-raises a cached failure as a fresh exception built with ``type(exc)(*exc.args)``.
Every class here is therefore constructible from its message alone: no class adds an
``__init__`` parameter, and no class keeps state outside ``args``. :class:`SvgSyntaxError`
carries the expat error only through ``__cause__`` and copies the line and the column into its
message.

Every message has the same shape, built by :func:`describe`: what was found, where (a 1-based
file line, when one is known), and the fix.

## Classes

### `SvgBlockError`

The specmgr block is present but not accepted (count, element, content, size).

**Methods:**

- `add_note(self, object, /)`
  Exception.add_note(note) --
  add a note to the exception

- `with_traceback(self, object, /)`
  Exception.with_traceback(tb) --
  set self.__traceback__ to tb and return self.


### `SvgNotAdoptedError`

The file has no specmgr block: it is an SVG file, but not a specmgr document yet.

**Methods:**

- `add_note(self, object, /)`
  Exception.add_note(note) --
  add a note to the exception

- `with_traceback(self, object, /)`
  Exception.with_traceback(tb) --
  set self.__traceback__ to tb and return self.


### `SvgParseError`

An ``svg`` file or body is not accepted; the message names the cause and the fix.

**Methods:**

- `add_note(self, object, /)`
  Exception.add_note(note) --
  add a note to the exception

- `with_traceback(self, object, /)`
  Exception.with_traceback(tb) --
  set self.__traceback__ to tb and return self.


### `SvgPrecheckError`

The text is not in the accepted input form: its encoding, a DOCTYPE or an entity, or its size.

**Methods:**

- `add_note(self, object, /)`
  Exception.add_note(note) --
  add a note to the exception

- `with_traceback(self, object, /)`
  Exception.with_traceback(tb) --
  set self.__traceback__ to tb and return self.


### `SvgRootError`

The root element is not an unprefixed ``svg`` element with content in the SVG namespace.

**Methods:**

- `add_note(self, object, /)`
  Exception.add_note(note) --
  add a note to the exception

- `with_traceback(self, object, /)`
  Exception.with_traceback(tb) --
  set self.__traceback__ to tb and return self.


### `SvgSecurityError`

The content is not within the closed security allowlist.

**Methods:**

- `add_note(self, object, /)`
  Exception.add_note(note) --
  add a note to the exception

- `with_traceback(self, object, /)`
  Exception.with_traceback(tb) --
  set self.__traceback__ to tb and return self.


### `SvgSyntaxError`

The text is not well-formed XML; the expat error is the ``__cause__``.

**Methods:**

- `add_note(self, object, /)`
  Exception.add_note(note) --
  add a note to the exception

- `with_traceback(self, object, /)`
  Exception.with_traceback(tb) --
  set self.__traceback__ to tb and return self.


### `SvgTitleError`

The root ``title`` element is missing, empty, or present where none may be.

**Methods:**

- `add_note(self, object, /)`
  Exception.add_note(note) --
  add a note to the exception

- `with_traceback(self, object, /)`
  Exception.with_traceback(tb) --
  set self.__traceback__ to tb and return self.


## Functions

### `describe(cause: 'str', fix: 'str', *, line: 'int | None' = None) -> 'str'`

Build one failure message: the cause, the file line when known, and the fix.

Parameters
----------
cause:
    What was found, as one clause without a final full stop.
fix:
    What the author does about it, as one clause without a final full stop.
line:
    The 1-based file line the cause is on, or ``None`` when no single line applies.

Returns
-------
str
    ``"svg: {cause} (file line {line}); fix: {fix}"``, without the line part when ``line`` is
    ``None``.


### `syntax_error(error: 'expat.ExpatError') -> 'SvgSyntaxError'`

Build the :class:`SvgSyntaxError` for an expat error (raise it ``from`` that error).

The expat error itself is not kept on the result: its text, line and column are copied into
the message, so the result is rebuilt unchanged by ``type(exc)(*exc.args)``.

Parameters
----------
error:
    The error ``xml.parsers.expat`` raised for text that is not well-formed XML.

Returns
-------
SvgSyntaxError
    The failure to raise.

