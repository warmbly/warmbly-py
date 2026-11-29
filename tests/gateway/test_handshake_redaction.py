"""The WebSocket handshake never puts a credential in the SDK's debug logs."""

from __future__ import annotations

import asyncio
import logging

import pytest
from websockets.asyncio.server import ServerConnection, serve

from warmbly._utils._logs import RedactingLoggerAdapter, logger
from warmbly.gateway._connection import AsyncGatewayClient


def test_adapter_redacts_sensitive_header_values(
    caplog: pytest.LogCaptureFixture,
) -> None:
    adapter = RedactingLoggerAdapter(logger, {})
    with caplog.at_level(logging.DEBUG, logger="warmbly"):
        adapter.debug("> %s: %s", "X-Warmbly-Token", "wmbly_live_secret")
        adapter.debug("> %s: %s", "Host", "api.warmbly.com")
        adapter.debug("> GET %s HTTP/1.1", "/socket/websocket?token=eyJjwt&vsn=2.0.0")
        adapter.debug("> %s", b"frame wmat_secret")
        adapter.debug("%d frames", 3)
    text = caplog.text
    assert "wmbly_live_secret" not in text
    assert "eyJjwt" not in text
    assert "wmat_secret" not in text
    assert "X-Warmbly-Token: [redacted]" in text
    assert "Host: api.warmbly.com" in text
    assert "?token=[redacted]&vsn=2.0.0" in text
    assert "3 frames" in text


def test_adapter_skips_disabled_levels(caplog: pytest.LogCaptureFixture) -> None:
    adapter = RedactingLoggerAdapter(logger, {})
    with caplog.at_level(logging.WARNING, logger="warmbly"):
        adapter.debug("> %s: %s", "Authorization", "Bearer x")
    assert caplog.records == []


@pytest.mark.anyio
@pytest.mark.parametrize("token", ["wmbly_live_secret", "eyJhbGciOiJIUzI1NiJ9.jwt"])
async def test_handshake_logs_hide_the_credential(
    anyio_backend: str, caplog: pytest.LogCaptureFixture, token: str
) -> None:
    if anyio_backend != "asyncio":
        pytest.skip("the gateway runs on asyncio")

    async def handler(ws: ServerConnection) -> None:
        await ws.wait_closed()

    async with serve(handler, "127.0.0.1", 0) as server:
        port = next(iter(server.sockets)).getsockname()[1]
        client = AsyncGatewayClient(token=token, base_url=f"ws://127.0.0.1:{port}")
        with caplog.at_level(logging.DEBUG, logger="warmbly"):
            await asyncio.wait_for(client._open_socket(), timeout=5)
        await client.close()
    assert "> GET" in caplog.text
    assert token not in caplog.text
    assert "[redacted]" in caplog.text
