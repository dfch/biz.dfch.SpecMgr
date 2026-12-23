#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 060.110 -- send the embedded files through the tools that rewrite SVG without a person
#
# Host:    the developer machine (nxt).
# Who:     agent or owner. Run the 060-100 script first.
# Effect:  Runs every available rewriter over every file of bin/work/embedded/ and writes its output to
#          bin/work/rewritten/<tool>/<corpus>/<name>.svg (ignored by git). Always available: xmllint --format,
#          xmllint --nocdata, xmllint --c14n, Python ElementTree, Python minidom. Used when installed: scour, svgo,
#          inkscape (plain and Inkscape SVG export). With --net the script may also fetch scour (uvx) and svgo (npx)
#          from the package registries; without --net it never uses the network. With INKSCAPE_IMAGE set, inkscape
#          runs in that local Docker image (--network none). Run the 060-130 script afterwards to classify.
#          Writes bin/results/060-110-roundtrip-rewriters-<UTC>.log and .json.
# Usage:   bin/060-110-00-roundtrip-rewriters.py [--net]
# Env:     INKSCAPE_IMAGE (optional)
"""Run the automatic SVG rewriters over the embedded files."""

import os
import shutil
import subprocess
import sys
import xml.dom.minidom
import xml.etree.ElementTree as ET
from pathlib import Path

import svgspike as s


def _cmd(args: list[str], out: Path, stdout_to_file: bool) -> str | None:
    proc = subprocess.run(args, capture_output=True, timeout=180, check=False)
    if proc.returncode != 0:
        return (proc.stderr or proc.stdout).decode("utf-8", "replace").strip().splitlines()[-1][:160]
    if stdout_to_file:
        out.write_bytes(proc.stdout)
    return None


def _etree(src: Path, out: Path) -> str | None:
    ET.register_namespace("", s.SVG_NS)
    ET.register_namespace("xlink", s.XLINK_NS)
    ET.parse(src).write(out, encoding="utf-8", xml_declaration=True)
    return None


def _minidom(src: Path, out: Path) -> str | None:
    out.write_bytes(xml.dom.minidom.parseString(src.read_bytes()).toxml(encoding="utf-8"))
    return None


def rewriters(net: bool) -> dict:
    """Return {tool name: callable(src, out) -> error text or None} for every usable rewriter."""
    tools: dict = {
        "xmllint-format": lambda a, b: _cmd(["xmllint", "--format", str(a)], b, True),
        "xmllint-nocdata": lambda a, b: _cmd(["xmllint", "--nocdata", str(a)], b, True),
        "xmllint-c14n": lambda a, b: _cmd(["xmllint", "--c14n", str(a)], b, True),
        "python-etree": _etree,
        "python-minidom": _minidom,
    }
    if not shutil.which("xmllint"):
        tools = {k: v for k, v in tools.items() if not k.startswith("xmllint")}
    scour = ["scour"] if shutil.which("scour") else (["uvx", "scour"] if net and shutil.which("uvx") else None)
    if scour:
        tools["scour"] = lambda a, b: _cmd([*scour, "-i", str(a), "-o", str(b)], b, False)
        tools["scour-keep-editor-data"] = lambda a, b: _cmd(
            [*scour, "--keep-editor-data", "-i", str(a), "-o", str(b)], b, False
        )
    svgo = ["svgo"] if shutil.which("svgo") else (["npx", "--yes", "svgo"] if net and shutil.which("npx") else None)
    if svgo:
        tools["svgo-default"] = lambda a, b: _cmd([*svgo, str(a), "-o", str(b)], b, False)
    image = os.environ.get("INKSCAPE_IMAGE")
    if shutil.which("inkscape") or image:

        def inkscape(plain: bool):
            def run(a: Path, b: Path) -> str | None:
                flags = ["--export-plain-svg"] if plain else []
                if image:
                    base = [
                        "docker",
                        "run",
                        "--rm",
                        "--network",
                        "none",
                        "-u",
                        f"{os.getuid()}:{os.getgid()}",
                        "-e",
                        "HOME=/tmp",
                        "-v",
                        f"{a.parent}:/in:ro",
                        "-v",
                        f"{b.parent}:/out",
                        image,
                        "inkscape",
                    ]
                    return _cmd([*base, f"/in/{a.name}", *flags, f"--export-filename=/out/{b.name}"], b, False)
                return _cmd(["inkscape", str(a), *flags, f"--export-filename={b}"], b, False)

            return run

        tools["inkscape-plain-svg"] = inkscape(True)
        tools["inkscape-inkscape-svg"] = inkscape(False)
    return tools


def main() -> int:
    run = s.Run("060-110", "roundtrip-rewriters")
    net = "--net" in sys.argv[1:]
    sources = sorted((s.WORK / "embedded").rglob("*.svg"))
    if not sources:
        return run.finish("FAIL no embedded file; run the 060-100 script first")
    tools = rewriters(net)
    run.log(f"network use allowed: {net}; rewriters: {', '.join(tools)}")
    errors: dict = {}
    for tool, fn in tools.items():
        done = 0
        for src in sources:
            out = s.WORK / "rewritten" / tool / src.parent.name / src.name
            out.parent.mkdir(parents=True, exist_ok=True)
            try:
                error = fn(src, out)
            except Exception as exc:  # noqa: BLE001 -- a spike records every tool failure instead of stopping
                error = f"{type(exc).__name__}: {exc}"[:160]
            if error:
                out.unlink(missing_ok=True)
                errors.setdefault(tool, {})[src.name] = error
            else:
                done += 1
        run.log(f"{tool}: {done} of {len(sources)} rewritten, {len(errors.get(tool, {}))} failed")
    run.data.update(tools=sorted(tools), sources=len(sources), errors=errors, net=net)
    return run.finish(f"PASS {len(tools)} rewriters over {len(sources)} files")


if __name__ == "__main__":
    s.main_guard(main)
