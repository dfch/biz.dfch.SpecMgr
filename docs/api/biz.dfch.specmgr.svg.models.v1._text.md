# `biz.dfch.specmgr.svg.models.v1._text`

The text set of an ``svg`` document (feat-275-svg Phase 100, REQ-017).

The text set is what ``find_related``/``find_similar_text`` embed and what ``list_references``
scans for an ``svg`` document: the text of the root ``title`` element and the text of the root
``desc`` element, and nothing else. Labels inside the drawing (``text`` elements) and nested
``title``/``desc`` elements (tooltips) are not part of it.

## Functions

### `compose_text_set(title: 'str', desc: 'str | None') -> 'str'`

Return the text set of a document: the root ``title`` text, then the root ``desc`` text.

Parameters
----------
title:
    The text of the root ``title`` element.
desc:
    The text of the root ``desc`` element, or ``None`` when the document has none.

Returns
-------
str
    Both parts whitespace-normalized, the title on the first line and the ``desc`` (when
    it is not empty) on the second.


### `normalize_text(value: 'str') -> 'str'`

Return ``value`` whitespace-normalized: runs of whitespace become one space, ends trimmed.

Parameters
----------
value:
    The character data of an element.

Returns
-------
str
    The normalized text; an empty string when ``value`` holds only whitespace.

