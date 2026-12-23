# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""feat-275-svg spike (Phases 050 to 090) -- shared prototype code for the bin/ scripts.

Spike code only: it is not part of the specmgr package, nothing in src/ or tests/ imports it, and it is
standard library only. It prototypes the four ideas the spike must prove or refute:

* locate():  find the specmgr block, the root element and the root title by their BYTE SPANS with expat
             (no hand-written XML scanner), and read the block by its XML meaning (CDATA or escaped text).
* split():   file bytes -> (frontmatter YAML text, body bytes); the body is the file with the block removed.
* compose(): (body bytes, YAML text) -> file bytes; the block is written in one canonical form at one place.
* check_security(): a closed allowlist (bin/data/allowlist.json) instead of a blocklist.

It also holds the small run/log helper every script uses (results in bin/results/, a final RESULT line).
"""

from __future__ import annotations

import datetime
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from xml.parsers import expat

BIN = Path(__file__).resolve().parent
FEAT = BIN.parent
WORK = BIN / "work"
RESULTS = BIN / "results"
CORPUS_USER = BIN / "corpus" / "user"
CORPUS_USER_ROUNDTRIP = BIN / "corpus" / "user-roundtrip"

SVG_NS = "http://www.w3.org/2000/svg"
XHTML_NS = "http://www.w3.org/1999/xhtml"
XLINK_NS = "http://www.w3.org/1999/xlink"
XML_NS = "http://www.w3.org/XML/1998/namespace"
BLOCK_ID = "specmgr"
MAX_FILE_BYTES = 4 * 1024 * 1024
_SEP = "\x1f"

SAMPLE_YAML = (
    "---\n"
    "classification: null\n"
    "created: '2026-11-28T07:00:00.000+01:00'\n"
    "id: 0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c\n"
    "status: draft\n"
    "type: svg\n"
    "updated: '2026-11-28T07:00:00.000+01:00'\n"
    "version: 1.0.0\n"
    "---"
)


class Unsupported(Exception):
    """The input has a form the prototype rejects on purpose (the reason is the message)."""


@dataclass
class Elem:
    """One element the locator keeps: its name, byte span and what it contains."""

    uri: str
    local: str
    start: int
    end: int = -1
    depth: int = 0
    attrs: dict[str, str] = field(default_factory=dict)
    text: str = ""
    cdata_sections: int = 0
    child_elements: int = 0
    comments: int = 0
    pis: int = 0
    text_outside_cdata: bool = False


@dataclass
class Located:
    """The result of locate(): the root, every id="specmgr" element and the root title and desc."""

    root: Elem
    root_start_tag_end: int
    root_self_closing: bool
    root_prefix: str
    blocks: list[Elem]
    title: Elem | None
    desc: Elem | None
    element_count: int


def tag_end(data: bytes, start: int) -> int:
    """Return the index after the `>` that closes the tag starting at `start` (quote-aware)."""
    quote = 0
    for i in range(start, len(data)):
        c = data[i]
        if quote:
            if c == quote:
                quote = 0
        elif c in (0x22, 0x27):
            quote = c
        elif c == 0x3E:
            return i + 1
    raise Unsupported("unterminated tag")


def precheck(data: bytes) -> str | None:
    """Return the reason the raw bytes are rejected before any XML parsing, or None."""
    if len(data) > MAX_FILE_BYTES:
        return "larger than 4 MiB"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return "not valid UTF-8"
    if "<!DOCTYPE" in text:
        return "contains <!DOCTYPE"
    if "<!ENTITY" in text:
        return "contains <!ENTITY"
    return None


def split_name(name: str) -> tuple[str, str]:
    """Split an expat namespace-processed name into (namespace URI, local name)."""
    if _SEP in name:
        uri, local = name.split(_SEP, 1)
        return uri, local
    return "", name


def locate(data: bytes) -> Located:
    """Parse `data` with expat and return the byte spans the block/title operations need."""
    reason = precheck(data)
    if reason:
        raise Unsupported(reason)
    parser = expat.ParserCreate(namespace_separator=_SEP)
    stack: list[Elem] = []
    state: dict = {"root": None, "blocks": [], "title": None, "desc": None, "count": 0, "cdata": False}

    def start(name: str, attrs: dict[str, str]) -> None:
        uri, local = split_name(name)
        elem = Elem(uri=uri, local=local, start=parser.CurrentByteIndex, depth=len(stack), attrs=dict(attrs))
        state["count"] += 1
        if stack:
            stack[-1].child_elements += 1
        else:
            state["root"] = elem
        stack.append(elem)

    def end(_name: str) -> None:
        elem = stack.pop()
        # expat reports an end tag at its `</`, but an empty-element tag (`<a/>`) at the byte AFTER the tag, so the
        # index alone cannot tell `<a/></b>` from `<a></a>`: the element's own start tag decides.
        own_tag_end = tag_end(data, elem.start)
        if data[own_tag_end - 2 : own_tag_end] == b"/>":
            elem.end = own_tag_end
        else:
            elem.end = data.index(b">", parser.CurrentByteIndex) + 1
        if elem.attrs.get("id") == BLOCK_ID:
            state["blocks"].append(elem)
        if elem.depth == 1 and elem.uri == SVG_NS:
            if elem.local == "title" and state["title"] is None:
                state["title"] = elem
            if elem.local == "desc" and state["desc"] is None:
                state["desc"] = elem

    def chars(text: str) -> None:
        if not stack:
            return
        for elem in stack:
            if elem is stack[-1] or elem.depth == 1:
                elem.text += text
        if not state["cdata"] and text.strip():
            stack[-1].text_outside_cdata = True

    def cdata_start() -> None:
        state["cdata"] = True
        if stack:
            stack[-1].cdata_sections += 1

    def cdata_end() -> None:
        state["cdata"] = False

    def comment(_text: str) -> None:
        if stack:
            stack[-1].comments += 1

    def pi(_target: str, _data: str) -> None:
        if stack:
            stack[-1].pis += 1

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    parser.StartCdataSectionHandler = cdata_start
    parser.EndCdataSectionHandler = cdata_end
    parser.CommentHandler = comment
    parser.ProcessingInstructionHandler = pi
    try:
        parser.Parse(data, True)
    except expat.ExpatError as exc:
        raise Unsupported(f"malformed XML: {exc}") from exc
    root: Elem = state["root"]
    if root.uri != SVG_NS or root.local != "svg":
        raise Unsupported(f"root is {{{root.uri}}}{root.local}, not an SVG root")
    start_tag_end = tag_end(data, root.start)
    raw_name = re.match(rb"<([^\s/>]+)", data[root.start :]).group(1).decode("utf-8")
    prefix = raw_name.split(":", 1)[0] + ":" if ":" in raw_name else ""
    return Located(
        root=root,
        root_start_tag_end=start_tag_end,
        root_self_closing=data[start_tag_end - 2 : start_tag_end] == b"/>",
        root_prefix=prefix,
        blocks=state["blocks"],
        title=state["title"],
        desc=state["desc"],
        element_count=state["count"],
    )


def block_form(block: Elem) -> str:
    """Classify how a located block is written: cdata, escaped, mixed, or empty."""
    if block.child_elements or block.comments or block.pis:
        return "mixed"
    if block.cdata_sections == 1 and not block.text_outside_cdata:
        return "cdata"
    if block.cdata_sections == 0 and block.text.strip():
        return "escaped"
    if not block.text.strip():
        return "empty"
    return "mixed"


def block_yaml(block: Elem) -> str:
    """Return the YAML text of a block read by its XML meaning (CDATA or escaped text alike)."""
    return block.text.strip()


def render_block(yaml_text: str, prefix: str = "") -> bytes:
    """Return the one canonical serialized form of the specmgr block."""
    if "]]>" in yaml_text:
        raise Unsupported("the frontmatter contains ]]>")
    return f'<{prefix}metadata id="{BLOCK_ID}"><![CDATA[\n{yaml_text}\n]]></{prefix}metadata>'.encode("utf-8")


def compose(body: bytes, yaml_text: str) -> bytes:
    """Insert the canonical block as the first child of the root of `body` (which has no block)."""
    loc = locate(body)
    if loc.blocks:
        raise Unsupported("the body already carries a specmgr block")
    if loc.root_self_closing:
        raise Unsupported("self-closing root element")
    at = loc.root_start_tag_end
    return body[:at] + b"\n" + render_block(yaml_text, loc.root_prefix) + body[at:]


def split(data: bytes) -> tuple[str, bytes]:
    """Return (YAML text, body): the body is `data` with the one specmgr block removed."""
    loc = locate(data)
    if len(loc.blocks) != 1:
        raise Unsupported(f"{len(loc.blocks)} specmgr blocks")
    block = loc.blocks[0]
    if block.local != "metadata" or block.uri != SVG_NS:
        raise Unsupported(f'id="{BLOCK_ID}" is on a {block.local} element')
    start = block.start
    if start - 1 == loc.root_start_tag_end and data[start - 1 : start] == b"\n":
        start -= 1
    return block_yaml(block), data[:start] + data[block.end :]


def xml_escape(text: str) -> str:
    """Escape character data for XML element content."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def insert_title(body: bytes, title: str) -> bytes:
    """Insert a root title as the first child of the root of `body` (which has none)."""
    loc = locate(body)
    if loc.title is not None:
        raise Unsupported("the body already has a root title")
    if loc.root_self_closing:
        raise Unsupported("self-closing root element")
    at = loc.root_start_tag_end
    element = f"<{loc.root_prefix}title>{xml_escape(title)}</{loc.root_prefix}title>".encode("utf-8")
    return body[:at] + b"\n" + element + body[at:]


def title_text(loc: Located) -> str:
    """Return the whitespace-normalized text of the root title, or an empty string."""
    return " ".join(loc.title.text.split()) if loc.title is not None else ""


# ----------------------------------------------------------------------------------------------------------------------
# Security allowlist (Phase 080)
# ----------------------------------------------------------------------------------------------------------------------

_URL_FN = re.compile(r"url\(\s*(['\"]?)([^)'\"]*)\1\s*\)", re.IGNORECASE)
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_SCHEME = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.\-]*):")
_DATA_IMAGE = re.compile(r"^data:image/(png|jpeg|gif|webp)(;base64)?,", re.IGNORECASE)
_FORBIDDEN_URL_ATTRS = {"src", "srcset", "poster", "data", "action", "formaction", "ping", "background"}


def load_allowlist() -> dict:
    """Load the draft allowlist data file."""
    return json.loads((BIN / "data" / "allowlist.json").read_text(encoding="utf-8"))


def _classify_url(value: str) -> str:
    """Return fragment, relative, data-image, link, or external for a URL value."""
    if _CONTROL.search(value):
        return "control-character"
    value = value.strip(" ")
    if value.startswith("#"):
        return "fragment"
    if _DATA_IMAGE.match(re.sub(r"\s+", "", value)):
        return "data-image"
    if value.startswith("//") or value.startswith("\\\\"):
        return "external"
    match = _SCHEME.match(value)
    if not match:
        return "relative"
    return "link" if match.group(1).lower() in ("http", "https", "mailto") else "external"


def _check_css(css: str, where: str, findings: list[tuple[str, str]]) -> None:
    if "@import" in css.lower():
        findings.append(("css-import", where))
    for match in _URL_FN.finditer(css):
        kind = _classify_url(match.group(2))
        if kind != "fragment":
            findings.append(("css-url-" + kind, f"{where}: {match.group(2)[:60]}"))


def check_security(data: bytes, allow: dict) -> list[tuple[str, str]]:
    """Return the allowlist findings for `data` as (rule, detail) pairs; an empty list means accepted."""
    findings: list[tuple[str, str]] = []
    svg_ok = set(allow["svg_elements"])
    xhtml_ok = set(allow["xhtml_elements"])
    parser = expat.ParserCreate(namespace_separator=_SEP)
    stack: list[tuple[str, str]] = []
    style_text: list[str] = []

    def start(name: str, attrs: dict[str, str]) -> None:
        uri, local = split_name(name)
        in_foreign = any(u == SVG_NS and n == "foreignObject" for u, n in stack)
        if uri == SVG_NS and local not in svg_ok:
            findings.append(("svg-element-not-allowed", local))
        elif uri == XHTML_NS and (local not in xhtml_ok or not in_foreign):
            findings.append(("xhtml-element-not-allowed", local))
        elif uri not in (SVG_NS, XHTML_NS) and in_foreign:
            findings.append(("foreign-element-in-foreignObject", f"{{{uri}}}{local}"))
        stack.append((uri, local))
        for attr_name, value in attrs.items():
            attr_uri, attr_local = split_name(attr_name)
            lowered = attr_local.lower()
            if lowered.startswith("on"):
                findings.append(("event-attribute", f"{local}@{attr_local}"))
            if attr_uri == XML_NS and attr_local == "base":
                findings.append(("xml-base", local))
            if attr_uri == "" and lowered in _FORBIDDEN_URL_ATTRS:
                findings.append(("url-attribute-not-allowed", f"{local}@{attr_local}"))
            if lowered == "href" and attr_uri in ("", XLINK_NS):
                kind = _classify_url(value)
                allowed = {"fragment"}
                if local == "a":
                    allowed |= {"link", "relative"}
                if local == "image" and uri == SVG_NS:
                    allowed |= {"data-image"}
                if kind not in allowed:
                    findings.append(("href-" + kind, f"{local}: {value[:60]}"))
            elif "url(" in value.lower() or lowered == "style":
                _check_css(value, f"{local}@{attr_local}", findings)

    def end(_name: str) -> None:
        uri, local = stack.pop()
        if local == "style" and uri in (SVG_NS, XHTML_NS):
            _check_css("".join(style_text), "style element", findings)
            style_text.clear()

    def chars(text: str) -> None:
        if stack and stack[-1][1] == "style":
            style_text.append(text)

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    try:
        parser.Parse(data, True)
    except expat.ExpatError as exc:
        findings.append(("malformed-xml", str(exc)))
    return findings


# ----------------------------------------------------------------------------------------------------------------------
# Run helper
# ----------------------------------------------------------------------------------------------------------------------


class Run:
    """Collect the log lines and the JSON result of one script run and write both to bin/results/."""

    def __init__(self, task: str, slug: str) -> None:
        self.stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.base = RESULTS / f"{task}-{slug}-{self.stamp}"
        self.lines: list[str] = []
        self.data: dict = {"task": task, "slug": slug, "utc": self.stamp}
        self.log(f"feat-275-svg spike, Task {task.replace('-', '.')} {slug} {self.stamp}")

    def log(self, line: str = "") -> None:
        """Print a line and keep it for the log file."""
        print(line)
        self.lines.append(line)

    def finish(self, result: str) -> int:
        """Write the log and the JSON result; return the exit code (0 for PASS, INFO and SKIP)."""
        self.log(f"RESULT: {result}")
        self.data["result"] = result
        RESULTS.mkdir(parents=True, exist_ok=True)
        self.base.with_suffix(".log").write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        self.base.with_suffix(".json").write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        return 0 if result.split()[0] in ("PASS", "INFO", "SKIP") else 1


def corpus_files() -> list[Path]:
    """Return every SVG of the corpora: synthetic, local, generated (C4/PlantUML) and user-supplied."""
    roots = [WORK / "corpus-synthetic", WORK / "corpus-local", WORK / "corpus-generated", CORPUS_USER]
    return sorted(p for root in roots if root.is_dir() for p in root.rglob("*.svg"))


def rel(path: Path) -> str:
    """Return `path` relative to bin/ for log output."""
    try:
        return str(path.relative_to(BIN))
    except ValueError:
        return str(path)


def newest_result(task: str) -> dict | None:
    """Return the newest JSON result of a task, or None when it has not run."""
    found = sorted(RESULTS.glob(f"{task}-*.json"))
    return json.loads(found[-1].read_text(encoding="utf-8")) if found else None


def main_guard(fn) -> None:
    """Run `fn` and exit with its return code."""
    sys.exit(fn())
