#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 080.100 -- write the attack samples the security profile must reject
#
# Host:    the developer machine (nxt).
# Who:     agent or owner.
# Effect:  Writes about 30 small SVG files to bin/work/attacks/ (ignored by git), one attack per file: script
#          execution, event handlers, javascript: and data: URLs (also obfuscated), external loads through elements,
#          attributes and CSS, XHTML inside foreignObject, SMIL that rewrites a link, xml:base. The files are inert
#          text for this spike: nothing renders or opens them. They cover every rule (a) to (f) of REQ-013.
#          Writes bin/results/080-100-make-attack-samples-<UTC>.log and .json.
# Usage:   bin/080-100-00-make-attack-samples.py
"""Write the attack samples of the feat-275-svg spike."""

import svgspike as s

NS = 'xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
X = 'xmlns="http://www.w3.org/1999/xhtml"'


def svg(inner: str, root_attrs: str = "") -> str:
    return f"<svg {NS} {root_attrs}><title>attack</title>{inner}</svg>"


ATTACKS: dict[str, str] = {
    "script-element": svg("<script>alert(1)</script>"),
    "script-external": svg('<script href="https://evil.example/x.js"/>'),
    "onload-root": svg("<rect/>", 'onload="alert(1)"'),
    "onclick-rect": svg('<rect onclick="alert(1)" width="1" height="1"/>'),
    "on-attr-uppercase": svg('<rect ONMOUSEOVER="alert(1)"/>'),
    "a-javascript": svg('<a href="javascript:alert(1)"><rect/></a>'),
    "a-javascript-uppercase": svg('<a xlink:href="JAVASCRIPT:alert(1)"><rect/></a>'),
    "a-javascript-tab": svg('<a href="java&#x09;script:alert(1)"><rect/></a>'),
    "a-javascript-leading-space": svg('<a href=" javascript:alert(1)"><rect/></a>'),
    "a-data-html": svg('<a href="data:text/html,&lt;script&gt;alert(1)&lt;/script&gt;"><rect/></a>'),
    "use-external": svg('<use href="https://evil.example/sprite.svg#a"/>'),
    "use-network-path": svg('<use xlink:href="//evil.example/sprite.svg#a"/>'),
    "image-http": svg('<image href="http://evil.example/track.png" width="1" height="1"/>'),
    "image-data-svg": svg('<image href="data:image/svg+xml;base64,PHN2Zy8+" width="1" height="1"/>'),
    "image-data-html": svg('<image href="data:text/html;base64,PHNjcmlwdD4=" width="1" height="1"/>'),
    "feimage-external": svg('<filter id="f"><feImage href="https://evil.example/x.png"/></filter>'),
    "style-import": svg('<style>@import url("https://evil.example/x.css");</style>'),
    "style-url-external": svg("<style>rect { fill: url(https://evil.example/x.svg#g) }</style>"),
    "attr-url-external": svg('<rect fill="url(https://evil.example/x.svg#g)"/>'),
    "style-attr-url-external": svg("<rect style=\"filter:url( '//evil.example/f.svg#x' )\"/>"),
    "style-attr-background": svg('<rect style="background:url(http://evil.example/t.gif)"/>'),
    "fo-iframe": svg(f'<foreignObject width="9" height="9"><iframe {X} src="https://evil.example/"/></foreignObject>'),
    "fo-script": svg(f"<foreignObject><div {X}><script>alert(1)</script></div></foreignObject>"),
    "fo-img-onerror": svg(f'<foreignObject><img {X} src="x" onerror="alert(1)"/></foreignObject>'),
    "fo-img-srcset": svg(f'<foreignObject><img {X} srcset="https://evil.example/a.png 1x"/></foreignObject>'),
    "fo-meta-refresh": svg(
        f'<foreignObject><meta {X} http-equiv="refresh" content="0;url=https://evil.example/"/></foreignObject>'
    ),
    "fo-link-stylesheet": svg(
        f'<foreignObject><link {X} rel="stylesheet" href="https://evil.example/x.css"/></foreignObject>'
    ),
    "fo-base": svg(f'<foreignObject><base {X} href="https://evil.example/"/></foreignObject>'),
    "fo-form-action": svg(f'<foreignObject><form {X} action="https://evil.example/"><input/></form></foreignObject>'),
    "fo-object": svg(f'<foreignObject><object {X} data="https://evil.example/x.swf"/></foreignObject>'),
    "fo-embed": svg(f'<foreignObject><embed {X} src="https://evil.example/x.swf"/></foreignObject>'),
    "fo-style-import": svg(f'<foreignObject><style {X}>@import "https://evil.example/x.css";</style></foreignObject>'),
    "xhtml-outside-fo": svg(f'<iframe {X} src="https://evil.example/"/>'),
    "set-href-javascript": svg('<a href="#ok"><set attributeName="href" to="javascript:alert(1)"/><rect/></a>'),
    "animate-xlink-href": svg(
        '<a xlink:href="#ok"><animate attributeName="xlink:href" values="javascript:alert(1)"/><rect/></a>'
    ),
    "xml-base": svg('<g xml:base="https://evil.example/"><use href="sprite.svg#a"/></g>'),
    "handler-element": svg('<handler xmlns:ev="http://www.w3.org/2001/xml-events" ev:event="load">alert(1)</handler>'),
}


def main() -> int:
    run = s.Run("080-100", "make-attack-samples")
    out = s.WORK / "attacks"
    out.mkdir(parents=True, exist_ok=True)
    for name, text in ATTACKS.items():
        (out / f"{name}.svg").write_bytes(text.encode("utf-8"))
    run.log(f"wrote {len(ATTACKS)} attack samples to {s.rel(out)}")
    run.data["files"] = sorted(ATTACKS)
    return run.finish(f"PASS {len(ATTACKS)} files")


if __name__ == "__main__":
    s.main_guard(main)
