# `biz.dfch.specmgr.svg.models`

SVG (``svg``) models -- the versioned schema and parser of ``svg`` documents.

Mirrors the layout of the markdown domains: one versioned sub-package (``v1``). Unlike theirs,
the parser is not built on the generic ``models/md`` engine; it reads XML with the Python
standard library (DEC 917cd16a-6509-4428-b196-a3f250b379ca).
