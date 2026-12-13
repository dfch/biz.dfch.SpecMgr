# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The egress proxy sidecar: an allowlisting HTTP `CONNECT` proxy (Task 210.110).

The Claude Code container sits on an `--internal` Docker network and has
no route out; this proxy, on that network and on `bridge`, is its only
way to the outside. It accepts `CONNECT <host>:<port>` only, and only for
an exact host name of the allowlist on the one allowed port; everything
else is answered with `403` (or `405` for another method, `400` for a
line longer than the stream limit or more than `MAX_HEADER_LINES` header
lines) and logged as `DENY`. It never looks into the tunnelled bytes.

Standard library only and self-contained (no import from the harness
package), because it runs as a single mounted file in the sidecar:

    python3 egress_proxy.py --allow api.anthropic.com,pypi.org --port 443 --listen-port 8888
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import sys

#: The only accepted request method.
METHOD_CONNECT: str = "CONNECT"

#: The size of one relay read in bytes.
RELAY_CHUNK_SIZE: int = 65536

#: The minimal number of tokens of a request line (`CONNECT host:port`).
MIN_REQUEST_TOKENS: int = 2

#: The longest accepted header block in lines (a guard against a flood).
MAX_HEADER_LINES: int = 100

#: The timeout of the upstream connect in seconds.
UPSTREAM_CONNECT_TIMEOUT_S: float = 30.0

#: The line endings that end a header block.
_END_OF_HEADERS: tuple[bytes, ...] = (b"\r\n", b"\n", b"")

_RESPONSE_ESTABLISHED: bytes = b"HTTP/1.1 200 Connection established\r\n\r\n"
_RESPONSE_BAD_REQUEST: bytes = b"HTTP/1.1 400 Bad Request\r\n\r\n"
_RESPONSE_FORBIDDEN: bytes = b"HTTP/1.1 403 Forbidden\r\n\r\n"
_RESPONSE_METHOD_NOT_ALLOWED: bytes = b"HTTP/1.1 405 Method Not Allowed\r\n\r\n"
_RESPONSE_BAD_GATEWAY: bytes = b"HTTP/1.1 502 Bad Gateway\r\n\r\n"


def parse_allowlist(text: str) -> frozenset[str]:
    """Parse a comma-separated host list.

    Args:
        text: The host names, comma-separated.

    Returns:
        The lower-cased, non-empty host names.
    """
    assert isinstance(text, str), type(text)
    result = frozenset(host.strip().lower() for host in text.split(",") if host.strip())
    return result


def parse_target(target: str) -> tuple[str, int] | None:
    """Split a `CONNECT` target into host and port.

    Args:
        target: The request target (`host:port`).

    Returns:
        (host, port), or None when the target is not `host:port` with an
        ASCII-digit port (`isdigit()` alone also accepts `¹²³`, which `int()`
        rejects).
    """
    assert isinstance(target, str), type(target)
    host, separator, port = target.rpartition(":")
    if not separator or not host or not (port.isascii() and port.isdigit()):
        return None
    result = (host.lower(), int(port))
    return result


def is_allowed(host: str, port: int, allowlist: frozenset[str], allowed_port: int) -> bool:
    """Decide one `CONNECT` request.

    Args:
        host: The requested host name.
        port: The requested port.
        allowlist: The allowed host names (exact match, no wildcard).
        allowed_port: The only allowed port.

    Returns:
        True iff the host is on the allowlist and the port is the allowed one.
    """
    assert isinstance(host, str), type(host)
    assert isinstance(port, int), type(port)
    result = port == allowed_port and host.lower() in allowlist
    return result


async def _relay(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    """Copy one direction of a tunnel until it ends, then close the writer."""
    try:
        while data := await reader.read(RELAY_CHUNK_SIZE):
            writer.write(data)
            await writer.drain()
    except (OSError, asyncio.IncompleteReadError):
        pass
    finally:
        with contextlib.suppress(OSError):
            writer.close()


async def _reply_and_close(writer: asyncio.StreamWriter, response: bytes) -> None:
    """Send a final response and close the client connection."""
    with contextlib.suppress(OSError):
        writer.write(response)
        await writer.drain()
    with contextlib.suppress(OSError):
        writer.close()


async def _read_request_head(reader: asyncio.StreamReader) -> list[str] | None:
    """Read the request line and the header block of one request.

    Args:
        reader: The client stream reader.

    Returns:
        The tokens of the request line, or None when the header block has
        more than `MAX_HEADER_LINES` lines (the request is rejected).

    Raises:
        ValueError: A line is longer than the stream limit (from `readline`).
    """
    tokens = (await reader.readline()).decode("latin-1").split()
    # One read more than MAX_HEADER_LINES: the line that ends the block.
    for _ in range(MAX_HEADER_LINES + 1):
        if (await reader.readline()) in _END_OF_HEADERS:
            return tokens
    return None


async def handle_client(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    allowlist: frozenset[str],
    allowed_port: int,
) -> None:
    """Serve one client connection.

    Args:
        reader: The client stream reader.
        writer: The client stream writer.
        allowlist: The allowed host names.
        allowed_port: The only allowed port.
    """
    try:
        try:
            tokens = await _read_request_head(reader)
        except ValueError as exc:  # a line longer than the stream limit (`readline`)
            print(f"DENY bad request {type(exc).__name__}", flush=True)
            await _reply_and_close(writer, _RESPONSE_BAD_REQUEST)
            return
        if tokens is None:
            print(f"DENY bad request more than {MAX_HEADER_LINES} header lines", flush=True)
            await _reply_and_close(writer, _RESPONSE_BAD_REQUEST)
            return
        if len(tokens) < MIN_REQUEST_TOKENS or tokens[0].upper() != METHOD_CONNECT:
            print(f"DENY method {' '.join(tokens[:MIN_REQUEST_TOKENS])}", flush=True)
            await _reply_and_close(writer, _RESPONSE_METHOD_NOT_ALLOWED)
            return
        try:
            target = parse_target(tokens[1])
        except ValueError as exc:  # second line of defence: never an uncaught error in the handler
            print(f"DENY bad request {type(exc).__name__}", flush=True)
            await _reply_and_close(writer, _RESPONSE_BAD_REQUEST)
            return
        if target is None or not is_allowed(target[0], target[1], allowlist, allowed_port):
            print(f"DENY {tokens[1]}", flush=True)
            await _reply_and_close(writer, _RESPONSE_FORBIDDEN)
            return
        try:
            upstream_reader, upstream_writer = await asyncio.wait_for(
                asyncio.open_connection(target[0], target[1]), UPSTREAM_CONNECT_TIMEOUT_S
            )
        except OSError as exc:  # incl. TimeoutError
            print(f"ERROR {tokens[1]} {type(exc).__name__}", flush=True)
            await _reply_and_close(writer, _RESPONSE_BAD_GATEWAY)
            return
        writer.write(_RESPONSE_ESTABLISHED)
        await writer.drain()
        print(f"ALLOW {tokens[1]}", flush=True)
        await asyncio.gather(_relay(reader, upstream_writer), _relay(upstream_reader, writer))
    except (OSError, UnicodeError, asyncio.IncompleteReadError) as exc:
        print(f"ERROR {type(exc).__name__}", flush=True)
        with contextlib.suppress(OSError):
            writer.close()


async def serve(listen_host: str, listen_port: int, allowlist: frozenset[str], allowed_port: int) -> None:
    """Run the proxy until the process is stopped.

    Args:
        listen_host: The address to listen on.
        listen_port: The port to listen on.
        allowlist: The allowed host names.
        allowed_port: The only allowed port.
    """

    async def handler(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await handle_client(reader, writer, allowlist, allowed_port)

    server = await asyncio.start_server(handler, listen_host, listen_port)
    print(f"LISTEN {listen_host}:{listen_port} allow={','.join(sorted(allowlist))} port={allowed_port}", flush=True)
    async with server:
        await server.serve_forever()


def main(argv: list[str] | None = None) -> int:
    """The entry point of the sidecar.

    Args:
        argv: The argument list (defaults to `sys.argv[1:]`).

    Returns:
        The process exit code.
    """
    parser = argparse.ArgumentParser(prog="egress_proxy", description="Allowlisting HTTP CONNECT proxy.")
    parser.add_argument("--allow", required=True, help="the allowed host names, comma-separated")
    parser.add_argument("--port", type=int, required=True, help="the only allowed target port")
    parser.add_argument("--listen-host", default="0.0.0.0", help="the address to listen on")  # noqa: S104 -- a sidecar
    parser.add_argument("--listen-port", type=int, required=True, help="the port to listen on")
    args = parser.parse_args(argv)
    allowlist = parse_allowlist(args.allow)
    if not allowlist:
        parser.error("--allow needs at least one host name")
    asyncio.run(serve(args.listen_host, args.listen_port, allowlist, args.port))
    return 0


if __name__ == "__main__":
    sys.exit(main())
