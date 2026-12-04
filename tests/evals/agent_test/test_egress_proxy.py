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
"""`agent_test.egress_proxy` tests: the allowlist decision and the proxy on loopback.

The proxy is exercised against a local upstream server on 127.0.0.1 only;
no test connects to another host.
"""

from __future__ import annotations

import asyncio
import contextlib
import io
import unittest

from agent_test import egress_proxy

_ALLOWLIST = frozenset({"api.anthropic.com", "pypi.org"})
_PORT = 443
_LOOPBACK = "127.0.0.1"


class TestAllowlist(unittest.TestCase):
    def test_parse_allowlist_lowercases_and_drops_empty_entries(self) -> None:
        result = egress_proxy.parse_allowlist(" API.anthropic.com, ,pypi.org,")

        self.assertEqual(result, _ALLOWLIST)

    def test_parse_target(self) -> None:
        self.assertEqual(egress_proxy.parse_target("PyPI.org:443"), ("pypi.org", 443))
        self.assertIsNone(egress_proxy.parse_target("pypi.org"))
        self.assertIsNone(egress_proxy.parse_target("pypi.org:https"))
        self.assertIsNone(egress_proxy.parse_target(":443"))

    def test_allowed_host_on_the_allowed_port(self) -> None:
        self.assertTrue(egress_proxy.is_allowed("pypi.org", _PORT, _ALLOWLIST, _PORT))
        self.assertTrue(egress_proxy.is_allowed("PYPI.org", _PORT, _ALLOWLIST, _PORT))

    def test_other_host_is_denied(self) -> None:
        self.assertFalse(egress_proxy.is_allowed("github.com", _PORT, _ALLOWLIST, _PORT))

    def test_subdomain_and_suffix_tricks_are_denied(self) -> None:
        self.assertFalse(egress_proxy.is_allowed("evil.pypi.org", _PORT, _ALLOWLIST, _PORT))
        self.assertFalse(egress_proxy.is_allowed("pypi.org.evil.example", _PORT, _ALLOWLIST, _PORT))

    def test_other_port_is_denied(self) -> None:
        self.assertFalse(egress_proxy.is_allowed("pypi.org", 80, _ALLOWLIST, _PORT))
        self.assertFalse(egress_proxy.is_allowed("pypi.org", 22, _ALLOWLIST, _PORT))

    def test_main_rejects_an_empty_allowlist(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            egress_proxy.main(["--allow", " , ", "--port", "443", "--listen-port", "8888"])


class TestProxyOnLoopback(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        async def echo(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            data = await reader.read(100)
            writer.write(b"echo:" + data)
            await writer.drain()
            writer.close()

        self.upstream = await asyncio.start_server(echo, _LOOPBACK, 0)
        self.upstream_port: int = self.upstream.sockets[0].getsockname()[1]
        allowlist = frozenset({_LOOPBACK})

        async def handler(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            with contextlib.redirect_stdout(io.StringIO()):
                await egress_proxy.handle_client(reader, writer, allowlist, self.upstream_port)

        self.proxy = await asyncio.start_server(handler, _LOOPBACK, 0)
        self.proxy_port: int = self.proxy.sockets[0].getsockname()[1]

    async def asyncTearDown(self) -> None:
        for server in (self.proxy, self.upstream):
            server.close()
            await server.wait_closed()

    async def _request(self, request: bytes, payload: bytes = b"") -> bytes:
        reader, writer = await asyncio.open_connection(_LOOPBACK, self.proxy_port)
        writer.write(request)
        await writer.drain()
        head = await reader.readuntil(b"\r\n\r\n")
        body = b""
        if payload:
            writer.write(payload)
            await writer.drain()
            body = await reader.read(100)
        writer.close()
        return head + body

    async def test_allowed_target_is_tunnelled(self) -> None:
        request = f"CONNECT {_LOOPBACK}:{self.upstream_port} HTTP/1.1\r\nHost: x\r\n\r\n".encode()

        result = await self._request(request, b"ping")

        self.assertTrue(result.startswith(b"HTTP/1.1 200"))
        self.assertTrue(result.endswith(b"echo:ping"))

    async def test_host_outside_the_allowlist_gets_403(self) -> None:
        request = f"CONNECT localhost:{self.upstream_port} HTTP/1.1\r\n\r\n".encode()

        result = await self._request(request)

        self.assertTrue(result.startswith(b"HTTP/1.1 403"))

    async def test_other_port_gets_403(self) -> None:
        request = f"CONNECT {_LOOPBACK}:{self.proxy_port} HTTP/1.1\r\n\r\n".encode()

        result = await self._request(request)

        self.assertTrue(result.startswith(b"HTTP/1.1 403"))

    async def test_other_method_gets_405(self) -> None:
        result = await self._request(b"GET http://127.0.0.1/ HTTP/1.1\r\nHost: x\r\n\r\n")

        self.assertTrue(result.startswith(b"HTTP/1.1 405"))

    async def test_malformed_target_gets_403(self) -> None:
        result = await self._request(b"CONNECT no-port HTTP/1.1\r\n\r\n")

        self.assertTrue(result.startswith(b"HTTP/1.1 403"))


if __name__ == "__main__":
    unittest.main()
