"""Tests for the Premium pool preference and warmup volume mode on ``emails``."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterator
from typing import Any

import httpx
import pytest
import respx

from warmbly import AsyncWarmbly, ErrorCode, Warmbly
from warmbly.resources.emails import EmailAccount, PremiumPoolPreference

BASE_URL = "https://api.warmbly.com/v1"
EID = "0c0f1a2b-3c4d-5e6f-7a8b-9c0d1e2f3a4b"

# Shaped like models.Email: warmup_tier and premium_pool_admitted_at are
# omitempty, premium_pool_preference and warmup_volume_mode always present.
MAILBOX: dict[str, Any] = {
    "id": EID,
    "email": "anna@acme.io",
    "provider": "gmail",
    "warmup_base": 10,
    "warmup_increase": 1,
    "warmup_max": 40,
    "warmup_pool_type": "premium",
    "warmup_tier": "premium",
    "premium_pool_preference": "prefer",
    "premium_pool_admitted_at": "2026-06-08T14:15:00Z",
    "warmup_volume_mode": "auto",
    "tags": [],
}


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


def _req(route: respx.Route) -> httpx.Request:
    return route.calls.last.request


def _check_mailbox(account: EmailAccount) -> None:
    assert account.warmup_pool_type == "premium"
    assert account.warmup_tier == "premium"
    assert account.premium_pool_preference == "prefer"
    assert account.premium_pool_admitted_at == "2026-06-08T14:15:00Z"
    assert account.warmup_volume_mode == "auto"
    assert not (account.model_extra or {})


def test_mailbox_without_slot_reads_none() -> None:
    data = {k: v for k, v in MAILBOX.items() if k != "premium_pool_admitted_at"}
    data.update(warmup_tier="regular", premium_pool_preference="never")
    account = EmailAccount.model_validate(data)
    assert account.premium_pool_admitted_at is None
    assert account.warmup_tier == "regular"
    assert account.premium_pool_preference == "never"


@respx.mock
def test_set_premium_pool_preference_sync(client: Warmbly) -> None:
    route = respx.patch(f"{BASE_URL}/emails/{EID}/premium-pool").mock(
        return_value=httpx.Response(
            200, json={"id": EID, "premium_pool_preference": "prefer"}
        )
    )
    out = client.emails.set_premium_pool_preference(EID, preference="prefer")
    req = _req(route)
    assert req.method == "PATCH"
    assert req.url.path == f"/v1/emails/{EID}/premium-pool"
    assert req.url.query == b""
    assert json.loads(req.content) == {"preference": "prefer"}
    assert isinstance(out, PremiumPoolPreference)
    assert out.id == EID
    assert out.premium_pool_preference == "prefer"


@respx.mock
@pytest.mark.anyio
async def test_set_premium_pool_preference_async(aclient: AsyncWarmbly) -> None:
    route = respx.patch(f"{BASE_URL}/emails/{EID}/premium-pool").mock(
        return_value=httpx.Response(
            200, json={"id": EID, "premium_pool_preference": "never"}
        )
    )
    out = await aclient.emails.set_premium_pool_preference(EID, preference="never")
    req = _req(route)
    assert req.method == "PATCH"
    assert req.url.path == f"/v1/emails/{EID}/premium-pool"
    assert json.loads(req.content) == {"preference": "never"}
    assert out.id == EID
    assert out.premium_pool_preference == "never"


@respx.mock
def test_set_premium_pool_preference_refused(client: Warmbly) -> None:
    respx.patch(f"{BASE_URL}/emails/{EID}/premium-pool").mock(
        return_value=httpx.Response(
            400,
            json={
                "error": "Bad Request",
                "message": "Preference must be auto, prefer or never.",
                "code": "invalid_premium_pool_preference",
                "request_id": "req_1",
            },
        )
    )
    from warmbly import BadRequestError

    with pytest.raises(BadRequestError) as exc:
        client.emails.set_premium_pool_preference(EID, preference="always")
    assert exc.value.code == ErrorCode.INVALID_PREMIUM_POOL_PREFERENCE


@respx.mock
def test_update_warmup_volume_mode_sync(client: Warmbly) -> None:
    route = respx.patch(f"{BASE_URL}/emails/{EID}").mock(
        return_value=httpx.Response(200, json=MAILBOX)
    )
    account = client.emails.update(EID, warmup_volume_mode="auto")
    assert _req(route).method == "PATCH"
    assert json.loads(_req(route).content) == {"warmup_volume_mode": "auto"}
    _check_mailbox(account)


@respx.mock
@pytest.mark.anyio
async def test_update_warmup_volume_mode_async(aclient: AsyncWarmbly) -> None:
    route = respx.patch(f"{BASE_URL}/emails/{EID}").mock(
        return_value=httpx.Response(200, json=MAILBOX)
    )
    account = await aclient.emails.update(
        EID, warmup_volume_mode="manual", warmup_max=30
    )
    assert json.loads(_req(route).content) == {
        "warmup_max": 30,
        "warmup_volume_mode": "manual",
    }
    _check_mailbox(account)


@respx.mock
def test_retrieve_reads_premium_pool_fields(client: Warmbly) -> None:
    respx.get(f"{BASE_URL}/emails/{EID}").mock(
        return_value=httpx.Response(200, json=MAILBOX)
    )
    _check_mailbox(client.emails.retrieve(EID))


def test_premium_pool_error_codes() -> None:
    assert (
        ErrorCode.INVALID_PREMIUM_POOL_PREFERENCE == "invalid_premium_pool_preference"
    )
    assert ErrorCode.PREMIUM_POOL_UNAVAILABLE == "premium_pool_unavailable"
    assert ErrorCode.PREMIUM_POOL_INVALID_SIZE == "premium_pool_invalid_size"
    assert (
        ErrorCode.PREMIUM_POOL_CHANGE_IN_PROGRESS == "premium_pool_change_in_progress"
    )
    assert ErrorCode.PREMIUM_POOL_PAYMENT_FAILED == "premium_pool_payment_failed"
