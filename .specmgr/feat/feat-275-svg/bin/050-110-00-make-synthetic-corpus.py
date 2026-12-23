#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 050.110 -- write the synthetic SVG corpus (one file per input form the plan argues about)
#
# Host:    the developer machine (nxt).
# Who:     agent or owner.
# Effect:  Writes about 25 small SVG files to bin/work/corpus-synthetic/ (ignored by git), each one a single input
#          form: plain, prefixed root, self-closing root, BOM, CRLF, DOCTYPE, title/desc variants, editor-style
#          metadata, draw.io-style foreignObject, embedded image, CSS. None of them carries a specmgr block.
#          Writes bin/results/050-110-make-synthetic-corpus-<UTC>.log and .json.
# Usage:   bin/050-110-00-make-synthetic-corpus.py
"""Write the synthetic corpus of the feat-275-svg spike."""

import svgspike as s

NS = 'xmlns="http://www.w3.org/2000/svg"'
RECT = '<rect x="1" y="1" width="8" height="8" fill="#4477aa"/>'
PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGBgAAAABQABh6FO1AAAAABJRU5ErkJggg=="

FILES: dict[str, str] = {
    "plain": f'<svg {NS} viewBox="0 0 10 10">\n  <title>Plain image</title>\n  {RECT}\n</svg>\n',
    "plain-no-title": f'<svg {NS} viewBox="0 0 10 10">\n  {RECT}\n</svg>\n',
    "single-line": f'<svg {NS} viewBox="0 0 10 10"><title>One line</title>{RECT}</svg>',
    "xml-declaration": f'<?xml version="1.0" encoding="UTF-8"?>\n<svg {NS} viewBox="0 0 10 10">\n  <title>Declared</title>\n  {RECT}\n</svg>\n',
    "xml-declaration-latin1": f'<?xml version="1.0" encoding="ISO-8859-1"?>\n<svg {NS}><title>Latin</title>{RECT}</svg>\n',
    "comment-before-root": f'<!-- Created with a tool -->\n<svg {NS} viewBox="0 0 10 10">\n  <title>Commented</title>\n  {RECT}\n</svg>\n',
    "prefixed-root": (
        '<svg:svg xmlns:svg="http://www.w3.org/2000/svg" viewBox="0 0 10 10">\n'
        '  <svg:title>Prefixed</svg:title>\n  <svg:rect width="8" height="8"/>\n</svg:svg>\n'
    ),
    "self-closing-root": f'<svg {NS} viewBox="0 0 10 10"/>\n',
    "attribute-with-gt": f'<svg {NS} viewBox="0 0 10 10" data-note="a > b">\n  <title>Greater than</title>\n  {RECT}\n</svg>\n',
    "bom": f'﻿<svg {NS} viewBox="0 0 10 10">\n  <title>With BOM</title>\n  {RECT}\n</svg>\n',
    "crlf": f'<svg {NS} viewBox="0 0 10 10">\r\n  <title>CRLF</title>\r\n  {RECT}\r\n</svg>\r\n',
    "doctype-illustrator": (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">\n'
        f'<svg version="1.1" {NS} viewBox="0 0 10 10">\n{RECT}\n</svg>\n'
    ),
    "doctype-entities": (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd" [\n'
        '  <!ENTITY ns_svg "http://www.w3.org/2000/svg">\n]>\n'
        f'<svg version="1.1" xmlns="&ns_svg;" viewBox="0 0 10 10">\n{RECT}\n</svg>\n'
    ),
    "title-empty": f"<svg {NS}>\n  <title/>\n  {RECT}\n</svg>\n",
    "title-with-markup": f"<svg {NS}>\n  <title>Flow <tspan>of</tspan> orders<!-- note --></title>\n  {RECT}\n</svg>\n",
    "title-nested-only": f"<svg {NS}>\n  <g><title>Tooltip of a group</title>{RECT}</g>\n</svg>\n",
    "title-not-first": f"<svg {NS}>\n  <defs/>\n  {RECT}\n  <title>Late title</title>\n</svg>\n",
    "desc-only": f"<svg {NS}>\n  <desc>Version 1.2 of the order flow. Drawn by hand.</desc>\n  {RECT}\n</svg>\n",
    "inkscape-style": (
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n<!-- Created with Inkscape -->\n'
        f'<svg {NS} xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"\n'
        '   xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"\n'
        '   xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:cc="http://creativecommons.org/ns#"\n'
        '   xmlns:dc="http://purl.org/dc/elements/1.1/" width="10mm" height="10mm" viewBox="0 0 10 10"\n'
        '   inkscape:version="1.3.2" sodipodi:docname="drawing.svg">\n'
        '  <sodipodi:namedview id="namedview1" pagecolor="#ffffff" inkscape:zoom="2"/>\n'
        '  <defs id="defs1"/>\n'
        '  <metadata id="metadata5">\n    <rdf:RDF>\n      <cc:Work rdf:about="">\n'
        "        <dc:title>Inkscape drawing</dc:title>\n      </cc:Work>\n    </rdf:RDF>\n  </metadata>\n"
        f'  <g inkscape:label="Layer 1" inkscape:groupmode="layer" id="layer1">\n    {RECT}\n  </g>\n</svg>\n'
    ),
    "drawio-style": (
        f'<svg {NS} xmlns:xlink="http://www.w3.org/1999/xlink" version="1.1" width="121px" height="61px" '
        'viewBox="-0.5 -0.5 121 61" content="&lt;mxfile host=&quot;app.diagrams.net&quot;&gt;&lt;/mxfile&gt;">'
        '<defs/><g><rect x="0" y="0" width="120" height="60" fill="rgb(255, 255, 255)" stroke="rgb(0, 0, 0)" '
        'pointer-events="all"/><g transform="translate(-0.5 -0.5)"><switch>'
        '<foreignObject pointer-events="none" width="100%" height="100%" '
        'requiredFeatures="http://www.w3.org/TR/SVG11/feature#Extensibility" style="overflow: visible; text-align: left;">'
        '<div xmlns="http://www.w3.org/1999/xhtml" style="display: flex; align-items: unsafe center; width: 118px;">'
        '<div style="box-sizing: border-box; font-size: 0px; text-align: center;">'
        '<div style="display: inline-block; font-size: 12px; font-family: Helvetica; color: rgb(0, 0, 0);">'
        "Order<br/><b>Service</b></div></div></div></foreignObject>"
        '<text x="60" y="34" fill="rgb(0, 0, 0)" font-family="Helvetica" font-size="12px" text-anchor="middle">'
        "Order Service</text></switch></g></g>"
        '<switch><g requiredFeatures="http://www.w3.org/TR/SVG11/feature#Extensibility"/>'
        '<a transform="translate(0,-5)" xlink:href="https://www.drawio.com/doc/faq/svg-export-text-problems" '
        'target="_blank"><text text-anchor="middle" font-size="10px" x="50%" y="100%">Text is not SVG - cannot display'
        "</text></a></switch></svg>"
    ),
    "embedded-png": (
        f'<svg {NS} xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 10 10">\n  <title>Embedded PNG</title>\n'
        f'  <image width="10" height="10" xlink:href="data:image/png;base64,{PNG[:40]}\n{PNG[40:]}"/>\n</svg>\n'
    ),
    "css-and-gradient": (
        f'<svg {NS} viewBox="0 0 10 10">\n  <title>Styled</title>\n  <style>.a {{ fill: url(#g); stroke: #333 }}</style>\n'
        '  <defs><linearGradient id="g"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/>'
        '</linearGradient><clipPath id="c"><rect width="5" height="5"/></clipPath></defs>\n'
        '  <rect class="a" width="8" height="8" clip-path="url(#c)" style="filter: url(\'#g\')"/>\n</svg>\n'
    ),
    "css-embedded-font": (
        f'<svg {NS} viewBox="0 0 10 10">\n  <title>Font</title>\n  <style>@font-face {{ font-family: "X"; '
        'src: url(data:font/woff2;base64,d09GMgABAAAAAA) format("woff2"); }</style>\n  <text x="1" y="8">a</text>\n</svg>\n'
    ),
    "link-and-use": (
        f'<svg {NS} viewBox="0 0 10 10">\n  <title>Links</title>\n  <defs><symbol id="s">{RECT}</symbol></defs>\n'
        '  <a href="https://example.org/spec"><use href="#s"/></a>\n</svg>\n'
    ),
    "animated": (
        f'<svg {NS} viewBox="0 0 10 10">\n  <title>Animated</title>\n  <rect width="8" height="8">'
        '<animate attributeName="opacity" values="0;1" dur="1s" repeatCount="indefinite"/></rect>\n</svg>\n'
    ),
    "foreign-id-specmgr": f'<svg {NS}>\n  <title>Clash</title>\n  <g id="specmgr">{RECT}</g>\n</svg>\n',
}


def main() -> int:
    run = s.Run("050-110", "make-synthetic-corpus")
    out = s.WORK / "corpus-synthetic"
    out.mkdir(parents=True, exist_ok=True)
    for name, text in FILES.items():
        (out / f"{name}.svg").write_bytes(text.encode("utf-8"))
        run.log(f"wrote {s.rel(out / (name + '.svg'))} ({len(text.encode('utf-8'))} bytes)")
    run.data["files"] = sorted(FILES)
    return run.finish(f"PASS {len(FILES)} files")


if __name__ == "__main__":
    s.main_guard(main)
