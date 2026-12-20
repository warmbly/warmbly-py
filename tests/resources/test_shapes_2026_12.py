"""Changed request and response shapes on routes the SDK already wraps.

Payloads are shaped after the Go structs (json tags) on the server, so each
test checks that the documented attributes are populated rather than left in
the model's extras.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterator
from typing import Any
from urllib.parse import parse_qs

import httpx
import pytest
import respx

from warmbly import AsyncWarmbly, Warmbly
from warmbly.resources.agency import AgencyRecord
from warmbly.resources.campaigns import Campaign
from warmbly.resources.contacts import CustomFieldKeys
from warmbly.resources.emails import EmailAccount
from warmbly.resources.groups import Group
from warmbly.resources.placement import PlacementOverview, PlacementTest
from warmbly.resources.social import SocialStatus
from warmbly.resources.store import (
    StoreDomain,
    StoreMailbox,
    StoreOrder,
    StoreQuote,
    StoreSignIn,
    StoreStatus,
)
from warmbly.resources.unibox import MessagePreview
from warmbly.resources.webhooks import WebhookEndpoint

BASE_URL = "https://api.warmbly.com/v1"
CID = "11111111-1111-4111-8111-111111111111"
EID = "22222222-2222-4222-8222-222222222222"
TID = "33333333-3333-4333-8333-333333333333"
GID = "44444444-4444-4444-8444-444444444444"
DID = "55555555-5555-4555-8555-555555555555"
CFA = "66666666-6666-4666-8666-666666666666"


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


def _query(req: httpx.Request) -> dict[str, list[str]]:
    return parse_qs(req.url.query.decode())


def _body(req: httpx.Request) -> Any:
    return json.loads(req.content)


# ---------------------------------------------------------------------------
# Campaigns: stop_on_company_reply, step_order_locked
# ---------------------------------------------------------------------------

CAMPAIGN: dict[str, Any] = {
    "id": CID,
    "name": "Q1",
    "status": "draft",
    "stop_on_reply": True,
    "stop_on_meeting": True,
    "stop_on_company_reply": True,
    "step_order_locked": False,
}


def _check_campaign(c: Campaign) -> None:
    assert c.stop_on_company_reply is True
    assert c.step_order_locked is False
    assert "stop_on_company_reply" not in (c.model_extra or {})
    assert "step_order_locked" not in (c.model_extra or {})


def test_campaign_list_row_has_no_step_order_lock() -> None:
    row = Campaign.model_validate({"id": CID, "stop_on_company_reply": False})
    assert row.stop_on_company_reply is False
    assert row.step_order_locked is None


@respx.mock
def test_campaign_create_and_update_send_stop_on_company_reply(
    client: Warmbly,
) -> None:
    create = respx.post(f"{BASE_URL}/campaigns").mock(
        return_value=httpx.Response(200, json=CAMPAIGN)
    )
    update = respx.patch(f"{BASE_URL}/campaigns/{CID}").mock(
        return_value=httpx.Response(200, json=CAMPAIGN)
    )
    get = respx.get(f"{BASE_URL}/campaigns/{CID}").mock(
        return_value=httpx.Response(200, json=CAMPAIGN)
    )
    _check_campaign(client.campaigns.create(name="Q1", stop_on_company_reply=True))
    assert _body(_req(create)) == {"name": "Q1", "stop_on_company_reply": True}
    _check_campaign(client.campaigns.update(CID, stop_on_company_reply=False))
    req = _req(update)
    assert req.method == "PATCH"
    assert _body(req) == {"stop_on_company_reply": False}
    _check_campaign(client.campaigns.retrieve(CID))
    assert _req(get).url.path == f"/v1/campaigns/{CID}"


@respx.mock
@pytest.mark.anyio
async def test_campaign_create_and_update_send_stop_on_company_reply_async(
    aclient: AsyncWarmbly,
) -> None:
    create = respx.post(f"{BASE_URL}/campaigns").mock(
        return_value=httpx.Response(200, json=CAMPAIGN)
    )
    update = respx.patch(f"{BASE_URL}/campaigns/{CID}").mock(
        return_value=httpx.Response(200, json=CAMPAIGN)
    )
    _check_campaign(
        await aclient.campaigns.create(name="Q1", stop_on_company_reply=True)
    )
    assert _body(_req(create)) == {"name": "Q1", "stop_on_company_reply": True}
    _check_campaign(await aclient.campaigns.update(CID, stop_on_company_reply=True))
    assert _body(_req(update)) == {"stop_on_company_reply": True}


# ---------------------------------------------------------------------------
# Emails: external_warmup
# ---------------------------------------------------------------------------

MAILBOX: dict[str, Any] = {
    "id": EID,
    "email": "anna@acme.io",
    "provider": "gmail",
    "external_warmup": True,
    "relay_folder_moves": True,
}


@respx.mock
def test_email_update_external_warmup(client: Warmbly) -> None:
    route = respx.patch(f"{BASE_URL}/emails/{EID}").mock(
        return_value=httpx.Response(200, json=MAILBOX)
    )
    out = client.emails.update(EID, external_warmup=True)
    req = _req(route)
    assert req.method == "PATCH"
    assert _body(req) == {"external_warmup": True}
    assert isinstance(out, EmailAccount)
    assert out.external_warmup is True
    assert "external_warmup" not in (out.model_extra or {})


@respx.mock
@pytest.mark.anyio
async def test_email_update_external_warmup_async(aclient: AsyncWarmbly) -> None:
    route = respx.patch(f"{BASE_URL}/emails/{EID}").mock(
        return_value=httpx.Response(200, json={**MAILBOX, "external_warmup": False})
    )
    out = await aclient.emails.update(EID, external_warmup=False)
    assert _body(_req(route)) == {"external_warmup": False}
    assert out.external_warmup is False


# ---------------------------------------------------------------------------
# Placement: managed network
# ---------------------------------------------------------------------------

OVERVIEW: dict[str, Any] = {
    "data": {
        "panels": [
            {
                "panel": "instance",
                "available": True,
                "seeds": 40,
                "families": [],
                "metered": True,
            }
        ],
        "managed": {
            "panel": "managed",
            "available": True,
            "seeds": 8,
            "families": [
                {"family": "google_workspace", "label": "Google Workspace", "seeds": 4},
                {"family": "microsoft365", "label": "Microsoft 365", "seeds": 4},
            ],
            "metered": False,
        },
        "managed_enabled": True,
        "usage": {"used": 1, "limit": 10},
        "workspace_seeds": 0,
        "seeds_per_test": 40,
        "spacing_seconds": 60,
    }
}

MANAGED_TEST: dict[str, Any] = {
    "id": TID,
    "sender_account_id": EID,
    "panel": "managed",
    "status": "failed",
    "pace": "spaced",
    "gap_minutes": 10,
    "managed_incomplete": True,
    "managed_providers": ["google_workspace", "microsoft365"],
    "summary": {"pending": 0},
    "families": [],
}


def _check_overview(ov: PlacementOverview) -> None:
    assert ov.managed_enabled is True
    assert ov.managed is not None
    assert ov.managed.panel == "managed"
    assert ov.managed.seeds == 8
    assert [f.family for f in ov.managed.families] == [
        "google_workspace",
        "microsoft365",
    ]
    assert "managed" not in (ov.model_extra or {})


def test_overview_from_an_older_server_has_no_managed_fields() -> None:
    ov = PlacementOverview.model_validate({"panels": []})
    assert ov.managed is None
    assert ov.managed_enabled is None


def test_managed_test_fields_parse() -> None:
    t = PlacementTest.model_validate(MANAGED_TEST)
    assert t.gap_minutes == 10
    assert t.managed_incomplete is True
    assert list(t.managed_providers) == ["google_workspace", "microsoft365"]
    assert not (t.model_extra or {})


@respx.mock
def test_placement_overview_with_sender(client: Warmbly) -> None:
    route = respx.get(f"{BASE_URL}/placement/overview").mock(
        return_value=httpx.Response(200, json=OVERVIEW)
    )
    out = client.placement.overview(sender_account_id=EID)
    req = _req(route)
    assert req.method == "GET"
    assert _query(req) == {"sender_account_id": [EID]}
    _check_overview(out.data)
    client.placement.overview()
    assert _req(route).url.query == b""


@respx.mock
@pytest.mark.anyio
async def test_placement_overview_with_sender_async(aclient: AsyncWarmbly) -> None:
    route = respx.get(f"{BASE_URL}/placement/overview").mock(
        return_value=httpx.Response(200, json=OVERVIEW)
    )
    out = await aclient.placement.overview(sender_account_id=EID)
    assert _query(_req(route)) == {"sender_account_id": [EID]}
    _check_overview(out.data)


@respx.mock
def test_placement_create_managed_test(client: Warmbly) -> None:
    route = respx.post(f"{BASE_URL}/placement/tests").mock(
        return_value=httpx.Response(201, json={"data": [MANAGED_TEST]})
    )
    out = client.placement.create_test(
        sender_account_id=EID,
        panel="managed",
        families=["microsoft365"],
        subject="Agenda for Thursday",
        body_plain="Would Thursday work?",
        tracking="off",
        pace="spaced",
        gap_minutes=15,
    )
    req = _req(route)
    assert req.method == "POST"
    assert _body(req) == {
        "sender_account_id": EID,
        "panel": "managed",
        "families": ["microsoft365"],
        "subject": "Agenda for Thursday",
        "body_plain": "Would Thursday work?",
        "tracking": "off",
        "pace": "spaced",
        "gap_minutes": 15,
    }
    assert out.data[0].gap_minutes == 10
    assert out.data[0].managed_incomplete is True


@respx.mock
@pytest.mark.anyio
async def test_placement_create_managed_test_async(aclient: AsyncWarmbly) -> None:
    route = respx.post(f"{BASE_URL}/placement/tests").mock(
        return_value=httpx.Response(201, json={"data": [MANAGED_TEST]})
    )
    out = await aclient.placement.create_test(
        sender_account_id=EID,
        panel="managed",
        subject="Hi",
        body_plain="Hello",
        gap_minutes=5,
    )
    body = _body(_req(route))
    assert body["gap_minutes"] == 5
    assert body["panel"] == "managed"
    assert list(out.data[0].managed_providers) == [
        "google_workspace",
        "microsoft365",
    ]


# ---------------------------------------------------------------------------
# Unibox: sort, read_state, waiting_on_me, draft thread filter
# ---------------------------------------------------------------------------

ROW: dict[str, Any] = {
    "id": "m1",
    "email_id": EID,
    "thread_id": "t1",
    "from_addr": ["lead@acme.io"],
    "to_addr": ["anna@acme.io"],
    "subject": "Re: hello",
    "snippet": "Thanks",
    "internal_date": "2026-12-01T10:00:00Z",
    "seen": True,
    "ai_draft_skip_reason": "not_a_question",
}

DRAFT: dict[str, Any] = {"id": "d1", "thread_id": "t1", "status": "pending"}


@respx.mock
def test_unibox_list_new_filters(client: Warmbly) -> None:
    route = respx.get(f"{BASE_URL}/unibox").mock(
        return_value=httpx.Response(200, json={"data": [ROW], "pagination": {}})
    )
    rows = list(
        client.unibox.list(
            folder="inbox", sort="oldest", read_state="unread", waiting_on_me=True
        )
    )
    q = _query(_req(route))
    assert q == {
        "folder": ["inbox"],
        "sort": ["oldest"],
        "read_state": ["unread"],
        "waiting_on_me": ["true"],
    }
    assert isinstance(rows[0], MessagePreview)
    assert rows[0].ai_draft_skip_reason == "not_a_question"
    assert "ai_draft_skip_reason" not in (rows[0].model_extra or {})
    list(client.unibox.list(waiting_on_me=False))
    assert _query(_req(route)) == {"waiting_on_me": ["false"]}


@respx.mock
@pytest.mark.anyio
async def test_unibox_list_new_filters_async(aclient: AsyncWarmbly) -> None:
    route = respx.get(f"{BASE_URL}/unibox").mock(
        return_value=httpx.Response(200, json={"data": [ROW], "pagination": {}})
    )
    rows = [
        r
        async for r in aclient.unibox.list(
            email_ids=[EID], sort="newest", read_state="read", waiting_on_me=True
        )
    ]
    assert _query(_req(route)) == {
        "email_ids": [EID],
        "sort": ["newest"],
        "read_state": ["read"],
        "waiting_on_me": ["true"],
    }
    assert rows[0].ai_draft_skip_reason == "not_a_question"


@respx.mock
def test_unibox_agent_drafts_for_thread(client: Warmbly) -> None:
    route = respx.get(f"{BASE_URL}/unibox/agent-drafts").mock(
        return_value=httpx.Response(200, json={"data": [DRAFT]})
    )
    drafts = list(client.unibox.list_agent_drafts(thread_id="t1"))
    req = _req(route)
    assert req.method == "GET"
    assert _query(req) == {"thread_id": ["t1"]}
    assert drafts[0].id == "d1"
    list(client.unibox.list_agent_drafts())
    assert _req(route).url.query == b""


@respx.mock
@pytest.mark.anyio
async def test_unibox_agent_drafts_for_thread_async(aclient: AsyncWarmbly) -> None:
    route = respx.get(f"{BASE_URL}/unibox/agent-drafts").mock(
        return_value=httpx.Response(200, json={"data": [DRAFT]})
    )
    drafts = [d async for d in aclient.unibox.list_agent_drafts(thread_id="t1")]
    assert _query(_req(route)) == {"thread_id": ["t1"]}
    assert drafts[0].thread_id == "t1"


# ---------------------------------------------------------------------------
# Categories: clear_on_reply
# ---------------------------------------------------------------------------

LABEL: dict[str, Any] = {
    "id": GID,
    "title": "Follow up",
    "color": "#f59e0b",
    "position": 2,
    "clear_on_reply": True,
    "created_at": "2026-12-01T10:00:00Z",
    "updated_at": "2026-12-01T10:00:00Z",
}


@respx.mock
def test_category_clear_on_reply(client: Warmbly) -> None:
    create = respx.post(f"{BASE_URL}/categories").mock(
        return_value=httpx.Response(200, json=LABEL)
    )
    update = respx.patch(f"{BASE_URL}/categories/{GID}").mock(
        return_value=httpx.Response(200, json={**LABEL, "clear_on_reply": False})
    )
    out = client.categories.create(title="Follow up", clear_on_reply=True)
    assert _body(_req(create)) == {"title": "Follow up", "clear_on_reply": True}
    assert isinstance(out, Group)
    assert out.clear_on_reply is True
    assert not (out.model_extra or {})
    out = client.categories.update(GID, clear_on_reply=False)
    req = _req(update)
    assert req.method == "PATCH"
    assert _body(req) == {"clear_on_reply": False}
    assert out.clear_on_reply is False


@respx.mock
@pytest.mark.anyio
async def test_category_clear_on_reply_async(aclient: AsyncWarmbly) -> None:
    create = respx.post(f"{BASE_URL}/categories").mock(
        return_value=httpx.Response(200, json=LABEL)
    )
    update = respx.patch(f"{BASE_URL}/categories/{GID}").mock(
        return_value=httpx.Response(200, json=LABEL)
    )
    out = await aclient.categories.create(title="Follow up", clear_on_reply=True)
    assert _body(_req(create)) == {"title": "Follow up", "clear_on_reply": True}
    assert out.clear_on_reply is True
    await aclient.categories.update(GID, title="Later", clear_on_reply=True)
    assert _body(_req(update)) == {"title": "Later", "clear_on_reply": True}


def test_folder_without_clear_on_reply_reads_none() -> None:
    folder = Group.model_validate({"id": GID, "title": "Inbound"})
    assert folder.clear_on_reply is None


# ---------------------------------------------------------------------------
# Contacts: custom-field filter types
# ---------------------------------------------------------------------------

FIELDS: dict[str, Any] = {
    "data": ["industry", "seniority"],
    "filter_types": ["equal", "contains", "starts_with", "ends_with"],
}


@respx.mock
def test_custom_fields_filter_types(client: Warmbly) -> None:
    route = respx.get(f"{BASE_URL}/contacts/custom-fields").mock(
        return_value=httpx.Response(200, json=FIELDS)
    )
    out = client.contacts.custom_fields()
    assert _req(route).method == "GET"
    assert isinstance(out, CustomFieldKeys)
    assert list(out.data) == ["industry", "seniority"]
    assert list(out.filter_types or []) == FIELDS["filter_types"]
    assert not (out.model_extra or {})


@respx.mock
@pytest.mark.anyio
async def test_custom_fields_filter_types_async(aclient: AsyncWarmbly) -> None:
    respx.get(f"{BASE_URL}/contacts/custom-fields").mock(
        return_value=httpx.Response(200, json={"data": ["industry"]})
    )
    out = await aclient.contacts.custom_fields()
    assert list(out.data) == ["industry"]
    assert out.filter_types is None


# ---------------------------------------------------------------------------
# Agency: can_add_clients
# ---------------------------------------------------------------------------


@respx.mock
def test_agency_can_add_clients(client: Warmbly) -> None:
    respx.get(f"{BASE_URL}/agency").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [
                    {
                        "id": "a1",
                        "name": "Acme",
                        "has_billing": True,
                        "can_add_clients": False,
                    }
                ],
                "billing_enabled": True,
            },
        )
    )
    out = client.agency.list()
    assert isinstance(out.data[0], AgencyRecord)
    assert out.data[0].can_add_clients is False
    assert not (out.data[0].model_extra or {})


@respx.mock
@pytest.mark.anyio
async def test_agency_can_add_clients_async(aclient: AsyncWarmbly) -> None:
    respx.get(f"{BASE_URL}/agency").mock(
        return_value=httpx.Response(
            200, json={"data": [{"id": "a1", "can_add_clients": True}]}
        )
    )
    out = await aclient.agency.list()
    assert out.data[0].can_add_clients is True


# ---------------------------------------------------------------------------
# Store: Cloudflare connects, subdomains, post-year pricing, sign-in servers
# ---------------------------------------------------------------------------

DOMAIN: dict[str, Any] = {
    "id": DID,
    "name": "mail.acme.io",
    "status": "pending",
    "source": "connected",
    "provider": "",
    "renewable": False,
    "expires_at": None,
    "auto_renew": False,
    "renew_micros": 0,
    "forwarding_url": "",
    "forwarding_status": "none",
    "mail_auth": {},
    "mailbox_count": 0,
    "nameservers": [],
    "connection": {
        "method": "cloudflare",
        "status": "pending",
        "expires_at": None,
        "checked_at": None,
        "current_nameservers": ["ns1.cloudflare.com"],
        "dns_provider": {
            "id": "cloudflare",
            "name": "Cloudflare",
            "connect": "cloudflare",
            "help_url": None,
        },
        "records_check": {
            "status": "missing",
            "missing": 2,
            "checked_at": "2026-12-01T10:00:00Z",
        },
    },
    "parent_domain": "acme.io",
    "dns_conflicts": [],
    "owner_verification": None,
    "transfer": None,
    "tracking_host": "",
    "created_at": "2026-12-01T10:00:00Z",
}


def _check_domain(d: StoreDomain) -> None:
    assert d.parent_domain == "acme.io"
    assert d.connection is not None
    assert d.connection.method == "cloudflare"
    assert d.connection.dns_provider is not None
    assert d.connection.dns_provider.name == "Cloudflare"
    assert d.connection.dns_provider.connect == "cloudflare"
    assert d.connection.dns_provider.help_url is None
    assert d.connection.records_check is not None
    assert d.connection.records_check.missing == 2
    assert d.connection.records_check.status == "missing"
    assert not (d.model_extra or {})
    assert not (d.connection.model_extra or {})


@respx.mock
def test_store_connect_domain_through_cloudflare(client: Warmbly) -> None:
    route = respx.post(f"{BASE_URL}/store/domains/connect").mock(
        return_value=httpx.Response(201, json=DOMAIN)
    )
    out = client.store.connect_domain(
        domain="mail.acme.io", method="cloudflare", cloudflare_account_id=CFA
    )
    req = _req(route)
    assert req.method == "POST"
    assert _body(req) == {
        "domain": "mail.acme.io",
        "method": "cloudflare",
        "cloudflare_account_id": CFA,
    }
    _check_domain(out)
    client.store.connect_domain(domain="acme.io", method="nameservers")
    assert _body(_req(route)) == {"domain": "acme.io", "method": "nameservers"}


@respx.mock
@pytest.mark.anyio
async def test_store_connect_domain_through_cloudflare_async(
    aclient: AsyncWarmbly,
) -> None:
    route = respx.post(f"{BASE_URL}/store/domains/connect").mock(
        return_value=httpx.Response(201, json=DOMAIN)
    )
    out = await aclient.store.connect_domain(
        domain="mail.acme.io", method="cloudflare", cloudflare_account_id=CFA
    )
    assert _body(_req(route))["cloudflare_account_id"] == CFA
    _check_domain(out)


SIGN_IN: dict[str, Any] = {
    "email": "anna@acme.io",
    "username": "anna@acme.io",
    "password": "pw-secret",
    "login_url": "https://accounts.google.com",
    "admin_console_url": None,
    "app_password": "abcd efgh ijkl mnop",
    "imap": {"host": "imap.gmail.com", "port": 993, "security": "ssl"},
    "smtp": {"host": "smtp.gmail.com", "port": 587, "security": "starttls"},
    "totp_secret": "JBSWY3DPEHPK3PXP",
    "totp_code": "123456",
    "totp_expires_at": "2026-12-01T10:00:30Z",
}


def _check_sign_in(s: StoreSignIn) -> None:
    assert s.app_password == "abcd efgh ijkl mnop"
    assert s.imap is not None and s.imap.host == "imap.gmail.com"
    assert s.imap.port == 993
    assert s.smtp is not None and s.smtp.security == "starttls"
    assert s.totp_secret == "JBSWY3DPEHPK3PXP"
    assert s.totp_code == "123456"
    assert s.totp_expires_at == "2026-12-01T10:00:30Z"
    assert not (s.model_extra or {})
    text = repr(s)
    for secret in ("pw-secret", "abcd efgh", "JBSWY3DPEHPK3PXP", "123456"):
        assert secret not in text


@respx.mock
def test_store_mailbox_sign_in_servers_and_totp(client: Warmbly) -> None:
    route = respx.post(f"{BASE_URL}/store/mailboxes/{DID}/sign-in").mock(
        return_value=httpx.Response(200, json=SIGN_IN)
    )
    _check_sign_in(client.store.mailbox_sign_in(DID))
    assert _req(route).method == "POST"


@respx.mock
@pytest.mark.anyio
async def test_store_mailbox_sign_in_servers_and_totp_async(
    aclient: AsyncWarmbly,
) -> None:
    respx.post(f"{BASE_URL}/store/mailboxes/{DID}/sign-in").mock(
        return_value=httpx.Response(200, json=SIGN_IN)
    )
    _check_sign_in(await aclient.store.mailbox_sign_in(DID))


def test_store_post_year_pricing_fields_parse() -> None:
    status = StoreStatus.model_validate(
        {
            "enabled": True,
            "mailbox_monthly_micros": 4000000,
            "after_first_year_increase_micros": 2000000,
        }
    )
    assert status.after_first_year_increase_micros == 2000000
    quote = StoreQuote.model_validate(
        {
            "id": "q1",
            "recurring_monthly_micros": 12000000,
            "after_first_year_increase_micros": 6000000,
        }
    )
    assert quote.after_first_year_increase_micros == 6000000
    mailbox = StoreMailbox.model_validate(
        {
            "id": "m1",
            "monthly_micros": 4000000,
            "after_first_year_monthly_micros": 6000000,
            "failure_reason": "domain_in_use",
        }
    )
    assert mailbox.after_first_year_monthly_micros == 6000000
    assert mailbox.failure_reason == "domain_in_use"
    order = StoreOrder.model_validate(
        {
            "id": "o1",
            "status": "completed",
            "mailbox_count": 3,
            "recurring_monthly_micros": 12000000,
            "after_first_year_increase_micros": 6000000,
        }
    )
    assert order.mailbox_count == 3
    assert order.recurring_monthly_micros == 12000000
    assert order.after_first_year_increase_micros == 6000000
    for model in (status, quote, mailbox, order):
        assert not (model.model_extra or {})


# ---------------------------------------------------------------------------
# Social status, webhook endpoints
# ---------------------------------------------------------------------------


@respx.mock
def test_social_status_stale(client: Warmbly) -> None:
    respx.get(f"{BASE_URL}/social/status").mock(
        return_value=httpx.Response(
            200, json={"available": True, "stale": True, "mode": "linked"}
        )
    )
    out = client.social.status()
    assert isinstance(out, SocialStatus)
    assert out.stale is True
    assert not (out.model_extra or {})


@respx.mock
@pytest.mark.anyio
async def test_social_status_stale_async(aclient: AsyncWarmbly) -> None:
    respx.get(f"{BASE_URL}/social/status").mock(
        return_value=httpx.Response(200, json={"available": True, "mode": "none"})
    )
    out = await aclient.social.status()
    assert out.stale is None


def test_webhook_endpoint_managed_by() -> None:
    ep = WebhookEndpoint.model_validate(
        {
            "id": "w1",
            "url": "https://api.graphkit.com/hooks/warmbly",
            "event_types": ["thread.archived"],
            "enabled": True,
            "oauth_application_id": "0a4d027d-145d-4f58-9fdc-cfe369c0e379",
            "managed_by": "graphkit",
        }
    )
    assert ep.managed_by == "graphkit"
    assert list(ep.event_types) == ["thread.archived"]
    assert not (ep.model_extra or {})


MESSAGE = {
    "id": "msg-1",
    "gmail_id": "",
    "uid": 42,
    "email_id": EID,
    "folder": "inbox",
    "parent_id": "",
    "thread_id": "th-1",
    "flags": ["\\\\Seen"],
    "from": ["Ada <ada@example.com>"],
    "to": ["sales@example.com"],
    "subject": "Re: hello",
    "body_plain": "hi",
}


@respx.mock
def test_unibox_retrieve_carries_mailbox_and_folder(client: Warmbly) -> None:
    respx.get(f"{BASE_URL}/unibox/msg-1").mock(
        return_value=httpx.Response(200, json=MESSAGE)
    )
    msg = client.unibox.retrieve("msg-1")
    assert msg.email_id == EID
    assert msg.folder == "inbox"
    assert msg.from_ == ["Ada <ada@example.com>"]
    assert not msg.model_extra


@pytest.mark.anyio
@respx.mock
async def test_async_unibox_retrieve_carries_mailbox_and_folder(
    aclient: AsyncWarmbly,
) -> None:
    respx.get(f"{BASE_URL}/unibox/msg-1").mock(
        return_value=httpx.Response(200, json=MESSAGE)
    )
    msg = await aclient.unibox.retrieve("msg-1")
    assert msg.email_id == EID
    assert msg.folder == "inbox"
