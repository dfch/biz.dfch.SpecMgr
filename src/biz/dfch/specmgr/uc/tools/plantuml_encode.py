# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""``@mcp.tool()`` wrapper: plantuml_encode (feat-185-uc-diagrams, Phase 120).

Direct, thin wrapper over ``plantuml.encode.encode_puml`` (Phase 110) --
the PlantUML classic text encoding (custom-base64 ``0-9A-Za-z-_`` over the
raw-deflate stream of the text's UTF-8 bytes, no prefix; the ``SoWkI…``
form, rulebook ``specmgr://uc/plantuml`` §5.1). Fully offline: no source,
no subprocess, no network.

The tool returns the **encoding itself** -- the ``{enc}`` payload of
``GET {base}/svg/{enc}`` -- not a full URL: it takes no base URL, and the
renderable URL is the configured server's base (``SPECMGR_PLANTUML_URL``
for the ``url`` source) with the encoding appended.
"""

from __future__ import annotations

from ...plantuml.encode import encode_puml
from ...server import mcp


@mcp.tool(
    name="plantuml_encode",
    title="Encode text to the PlantUML classic URL encoding",
    description=(
        "Encode PlantUML (or any) text to the PlantUML classic URL encoding (custom-base64 "
        "0-9A-Za-z-_ over the raw-deflate stream of the text's UTF-8 bytes, no prefix -- the "
        "SoWkI... form, rulebook §5.1). Returns the encoding itself, i.e. the {enc} payload of "
        "GET {base}/svg/{enc} -- the tool takes no base URL, so prepend the configured server "
        "base (SPECMGR_PLANTUML_URL for the url source) to build the renderable URL. Fully "
        "offline: no source, subprocess, or network is involved. Decode it back with the "
        "library's decode_puml (round-trip lossless)."
    ),
)
def plantuml_encode(text: str) -> str:
    """Encode ``text`` to the PlantUML classic URL encoding.

    Parameters
    ----------
    text:
        The diagram source (or any text) to encode.

    Returns
    -------
    str
        The classic (``SoWkI…``-form) encoding of ``text``'s UTF-8 bytes --
        the ``{enc}`` payload for ``GET {base}/svg/{enc}``. The tool takes
        no base URL, so the result is the encoding itself, not a full URL:
        prepend the configured server base to make it renderable.
    """
    result: str = encode_puml(text)
    return result
