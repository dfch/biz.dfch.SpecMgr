# `biz.dfch.specmgr.svg.tools._splice`

The line-range splice of an ``svg`` body for the generic ``update`` tool (feat-275-svg Task 150.100).

The coordinates are the ones of every other domain: the lines of ``str.splitlines()`` of the body
that ``get_svg(raw=True)`` returns (the same lines ``get_svg(raw=True, numbered=True)`` numbers),
and the coordinate checks and their messages are those of the shared
``general.tools._splice.splice_body``. The one difference is what happens to the lines outside the
range. The markdown splice rejoins every line with ``"\n"`` and ends the body with one line break;
for an ``svg`` body that would change characters outside the addressed range whenever the body does
not end with a line break (most diagram exports end directly after ``</svg>``) or a line ends with
another line terminator ``splitlines`` knows (U+0085, U+2028, U+2029, which XML allows in text).
REQ-005 P2 and ACC-010 require that only the addressed part of the body changes, so
:func:`splice_svg_body` keeps every line outside the range with its own terminator and keeps the
body's final line break, or its absence, as it was.

:func:`changed_range` gives the range a snippet describes when the stored body differs from the
splice result by more than the range: a specmgr block in the submitted fragment is removed after
the splice (REQ-012), so the stored body is then the splice result without that block.

## Functions

### `_terminator(line: 'str') -> 'str'`

Return the line terminator of ``line`` (one element of ``splitlines(keepends=True)``), or ``""``.


### `changed_range(pre_body: 'str', post_body: 'str') -> 'tuple[int, int]'`

Return the smallest line range of ``pre_body`` whose replacement gives ``post_body``.

The lines are ``splitlines()`` lines, as for every coordinate of ``update``: the range starts
after the longest common leading run of lines and ends before the longest common trailing run
that does not overlap it.

Parameters
----------
pre_body:
    The body before the change.
post_body:
    The body after the change.

Returns
-------
tuple[int, int]
    ``(offset, limit)`` in the coordinates of ``update`` on ``pre_body``; ``limit`` may be ``0``
    (a pure insert).


### `splice_svg_body(current_body: 'str', offset: 'int', limit: 'int | None', content: 'str') -> 'str'`

Replace the body-line range ``offset..offset + limit - 1`` of ``current_body`` with ``content``.

The range contract of ``general.tools._splice.splice_body`` (``limit`` omitted = through the
last line, ``0`` = a pure insert, ``offset = N + 1`` = append, an empty ``content`` deletes the
range); the inserted lines are ``content.splitlines()``, each ended with ``"\n"``. Every line
outside the range keeps its own terminator, and the result ends with a line break exactly when
``current_body`` does (see the module docstring).

Parameters
----------
current_body:
    The stored body (the text ``get_svg(raw=True)`` returns).
offset:
    The 1-based first line of the range; allowed ``1..N + 1``.
limit:
    The number of lines of the range, ``0`` for a pure insert, or ``None`` for through the last
    line.
content:
    The replacement fragment.

Returns
-------
str
    The spliced body.

Raises
------
ValueError
    Misused coordinates, with the messages of the shared ``splice_body``.

