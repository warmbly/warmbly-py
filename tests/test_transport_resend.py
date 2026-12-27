"""A request that may have reached the server is resent only when that is safe.

Transport failures (a timeout or a dropped connection) follow the same rule as
retryable statuses: an idempotent method, or a write carrying an
``Idempotency-Key``, is resent; a keyless write such as a multipart upload is
not, unless the connection was never opened.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Iterator

import httpx
import pytest
import respx

from warmbly import AsyncWarmbly, Omit, Warmbly
from warmbly._exceptions import APIConnectionError, APITimeoutError
from warmbly._models import BaseModel

BASE_URL = "https://api.warmbly.com/v1"
NO_KEY = {"headers": {"Idempotency-Key": Omit()}, "max_retries": 2}


@pytest.fixture
def client() -> Iterator[Warmbly]:
    c = Warmbly(api_key="wmbly_test", base_url=BASE_URL, max_retries=0)
    yield c
    c.close()


@pytest.fixture
async def aclient() -> AsyncIterator[AsyncWarmbly]:
    async with AsyncWarmbly(
        api_key="wmbly_test", base_url=BASE_URL, max_retries=0
    ) as c:
        yield c


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "sleep", lambda *_a, **_k: None)

    async def _noop(*_a: object, **_k: object) -> None:
        return None

    monkeypatch.setattr(asyncio, "sleep", _noop)


@pytest.mark.parametrize(
    ("exc", "raised"),
    [
        (httpx.ReadTimeout("slow"), APITimeoutError),
        (httpx.ReadError("dropped"), APIConnectionError),
    ],
)
@respx.mock
def test_keyless_write_not_resent_sync(
    client: Warmbly, exc: httpx.HTTPError, raised: type[Exception]
) -> None:
    route = respx.post(f"{BASE_URL}/raw").mock(side_effect=exc)
    with pytest.raises(raised):
        client.post("/raw", cast_to=BaseModel, body={"x": 1}, options=NO_KEY)
    assert route.call_count == 1


@pytest.mark.parametrize(
    "exc", [httpx.ConnectTimeout("no route"), httpx.ConnectError("refused")]
)
@respx.mock
def test_keyless_write_resent_when_never_sent_sync(
    client: Warmbly, exc: httpx.HTTPError
) -> None:
    route = respx.post(f"{BASE_URL}/raw").mock(
        side_effect=[exc, httpx.Response(200, json={"ok": True})]
    )
    client.post("/raw", cast_to=BaseModel, body={"x": 1}, options=NO_KEY)
    assert route.call_count == 2


@respx.mock
def test_keyed_write_resent_with_the_same_key_sync(client: Warmbly) -> None:
    route = respx.post(f"{BASE_URL}/raw").mock(
        side_effect=[httpx.ReadTimeout("slow"), httpx.Response(200, json={})]
    )
    client.post("/raw", cast_to=BaseModel, body={"x": 1}, options={"max_retries": 1})
    first, second = (call.request for call in route.calls)
    assert first.headers["Idempotency-Key"] == second.headers["Idempotency-Key"]


@pytest.mark.parametrize(
    ("exc", "raised"),
    [
        (httpx.ReadTimeout("slow"), APITimeoutError),
        (httpx.RemoteProtocolError("dropped"), APIConnectionError),
    ],
)
@respx.mock
@pytest.mark.anyio
async def test_keyless_write_not_resent_async(
    aclient: AsyncWarmbly, exc: httpx.HTTPError, raised: type[Exception]
) -> None:
    route = respx.post(f"{BASE_URL}/raw").mock(side_effect=exc)
    with pytest.raises(raised):
        await aclient.post("/raw", cast_to=BaseModel, body={"x": 1}, options=NO_KEY)
    assert route.call_count == 1


@respx.mock
@pytest.mark.anyio
async def test_keyless_write_resent_when_never_sent_async(
    aclient: AsyncWarmbly,
) -> None:
    route = respx.post(f"{BASE_URL}/raw").mock(
        side_effect=[httpx.ConnectTimeout("no route"), httpx.Response(200, json={})]
    )
    await aclient.post("/raw", cast_to=BaseModel, body={"x": 1}, options=NO_KEY)
    assert route.call_count == 2


@respx.mock
@pytest.mark.anyio
async def test_idempotent_method_resent_async(aclient: AsyncWarmbly) -> None:
    route = respx.get(f"{BASE_URL}/api-keys/k_1").mock(
        side_effect=[
            httpx.ReadError("dropped"),
            httpx.Response(200, json={"id": "k_1", "name": "ok"}),
        ]
    )
    key = await aclient.api_keys.retrieve("k_1", options={"max_retries": 1})
    assert key.id == "k_1"
    assert route.call_count == 2
