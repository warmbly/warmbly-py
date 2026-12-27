"""Bulk campaign actions, step append and reorder, a contact's sent email,
Unibox waiting-on-me, the outreach settings merge, store Cloudflare accounts
and domain lookup, and CompanyEnrich, sync and async."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterator

import httpx
import pytest
import respx

from warmbly import AsyncWarmbly, Warmbly

BASE_URL = "https://api.warmbly.com/v1"

CAMPAIGN = "8f1d6b2e-2b7a-4c9e-9a1f-0e6d4c3b2a10"
CONTACT = "3a5e9c71-4f2b-4d88-9a0c-1b7e5d2f6c34"
TASK = "5b6c7d8e-9f0a-4b1c-8d2e-3f4a5b6c7d8e"
DOMAIN = "d0d0d0d0-1111-4222-8333-444455556666"
CF = "cf0cf0cf-1111-4222-8333-444455556666"
CONN = "ce0ce0ce-1111-4222-8333-444455556666"

BULK = {
    "succeeded": 1,
    "failed": 1,
    "results": [
        {"id": CAMPAIGN, "ok": True},
        {
            "id": "1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e5f",
            "ok": False,
            "code": "empty_step_body",
            "message": "Step 1 has no body.",
        },
    ],
}

STEP = {
    "id": "7e3b0000-0000-4000-8000-000000000001",
    "campaign_id": CAMPAIGN,
    "name": "Step 2",
    "subject": "Following up",
    "body_plain": "Hi {{.FirstName}}",
    "body_html": "<p>Hi {{.FirstName}}</p>",
    "wait_after": 3,
    "position": 1,
    "thread_reply": True,
    "kind": "email",
}

MESSAGE = {
    "id": "a1a1a1a1-0000-4000-8000-000000000009",
    "gmail_id": "",
    "uid": 4211,
    "email_id": "e0e0e0e0-0000-4000-8000-000000000002",
    "folder": "sent",
    "parent_id": "",
    "thread_id": "thr-9",
    "flags": ["\\Seen"],
    "bcc": [],
    "cc": [],
    "date": "2026-12-01T10:00:00Z",
    "from": ["ada@send.example.com"],
    "in_reply_to": [],
    "message_id": "<abc@send.example.com>",
    "ReplyTo": ["replies@example.com"],
    "to": ["lead@example.org"],
    "subject": "Quick question",
    "size": 2048,
    "internal_date": "2026-12-01T10:00:01Z",
    "mod_seq": 77,
    "body_plain": "Hi Lead",
    "body_html": "<p>Hi Lead</p>",
    "body_truncated": False,
}

PREVIEW = {
    "id": "b2b2b2b2-0000-4000-8000-000000000010",
    "email_id": "e0e0e0e0-0000-4000-8000-000000000002",
    "thread_id": "thr-10",
    "from_addr": ["lead@example.org"],
    "to_addr": ["ada@send.example.com"],
    "subject": "Re: Quick question",
    "snippet": "Sounds good",
    "internal_date": "2026-12-02T08:00:00Z",
    "seen": False,
    "message_count": 2,
    "has_unread": True,
}

STORE_DOMAIN = {
    "id": DOMAIN,
    "name": "acme.com",
    "status": "pending",
    "source": "connected",
    "provider": "",
    "renewable": False,
    "expires_at": None,
    "auto_renew": False,
    "renew_micros": 0,
    "forwarding_url": "",
    "forwarding_status": "",
    "mail_auth": {},
    "mailbox_count": 0,
    "nameservers": [],
    "connection": {
        "method": "cloudflare",
        "status": "pending",
        "expires_at": None,
        "checked_at": "2026-12-19T12:00:00Z",
        "current_nameservers": ["ada.ns.cloudflare.com"],
        "dns_provider": {
            "id": "cloudflare",
            "name": "Cloudflare",
            "connect": "cloudflare",
            "help_url": "https://developers.cloudflare.com/dns/",
        },
        "records_check": {
            "status": "missing",
            "missing": 2,
            "checked_at": "2026-12-19T12:00:00Z",
        },
    },
    "parent_domain": None,
    "dns_conflicts": [],
    "owner_verification": None,
    "transfer": None,
    "tracking_host": "",
    "created_at": "2026-12-19T11:00:00Z",
}

LOOKUP = {
    "domain": "acme.com",
    "nameservers": ["ada.ns.cloudflare.com", "bob.ns.cloudflare.com"],
    "dns_provider": {
        "id": "cloudflare",
        "name": "Cloudflare",
        "connect": "cloudflare",
        "help_url": None,
    },
    "recommended_method": "cloudflare",
    "existing_id": DOMAIN,
}

CF_ACCOUNT = {
    "id": CF,
    "kind": "token",
    "account_name": "Acme Inc",
    "status": "active",
    "created_at": "2026-12-19T10:00:00Z",
}

ENRICH = {
    "data": {"name": "Acme", "domain": "acme.com", "id": "9007199254740993"},
    "credits_consumed": 1.5,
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


def _body(route: respx.Route) -> dict | None:
    content = route.calls.last.request.content
    return json.loads(content) if content else None


def _routes() -> dict[str, respx.Route]:
    ok = httpx.Response(200, json=BULK)
    return {
        "bulk_start": respx.post(f"{BASE_URL}/campaigns/bulk/start").mock(
            return_value=ok
        ),
        "bulk_stop": respx.post(f"{BASE_URL}/campaigns/bulk/stop").mock(
            return_value=ok
        ),
        "bulk_delete": respx.post(f"{BASE_URL}/campaigns/bulk/delete").mock(
            return_value=ok
        ),
        "pause": respx.post(f"{BASE_URL}/campaigns/{CAMPAIGN}/leads/bulk/pause").mock(
            return_value=ok
        ),
        "resume": respx.post(f"{BASE_URL}/campaigns/{CAMPAIGN}/leads/bulk/resume").mock(
            return_value=ok
        ),
        "create_step": respx.post(f"{BASE_URL}/campaigns/{CAMPAIGN}/steps").mock(
            return_value=httpx.Response(200, json=STEP)
        ),
        "append": respx.post(f"{BASE_URL}/campaigns/{CAMPAIGN}/steps/append").mock(
            return_value=httpx.Response(200, json=STEP)
        ),
        "reorder": respx.patch(f"{BASE_URL}/campaigns/{CAMPAIGN}/steps/reorder").mock(
            return_value=httpx.Response(200, json=STEP)
        ),
        "contact_email": respx.get(f"{BASE_URL}/contacts/{CONTACT}/emails/{TASK}").mock(
            return_value=httpx.Response(200, json=MESSAGE)
        ),
        "waiting": respx.get(f"{BASE_URL}/unibox/waiting-on-me").mock(
            return_value=httpx.Response(
                200,
                json={
                    "data": [PREVIEW],
                    "pagination": {"next_cursor": None, "has_more": False},
                },
            )
        ),
        "merge": respx.patch(f"{BASE_URL}/outreach/settings/merge").mock(
            return_value=httpx.Response(204)
        ),
        "settings": respx.get(f"{BASE_URL}/outreach/settings").mock(
            return_value=httpx.Response(
                200,
                json={
                    "bounce_pipeline": {"enabled": True},
                    "inbox_tagging": {"hold_on_not_now": True},
                },
            )
        ),
        "connect": respx.post(f"{BASE_URL}/store/domains/connect").mock(
            return_value=httpx.Response(201, json=STORE_DOMAIN)
        ),
        "lookup": respx.get(f"{BASE_URL}/store/domains/lookup").mock(
            return_value=httpx.Response(200, json=LOOKUP)
        ),
        "connection": respx.post(f"{BASE_URL}/store/domains/{DOMAIN}/connection").mock(
            return_value=httpx.Response(200, json=STORE_DOMAIN)
        ),
        "cf_list": respx.get(f"{BASE_URL}/store/cloudflare-accounts").mock(
            return_value=httpx.Response(200, json={"data": [CF_ACCOUNT]})
        ),
        "cf_connect": respx.post(f"{BASE_URL}/store/cloudflare-accounts").mock(
            return_value=httpx.Response(201, json=CF_ACCOUNT)
        ),
        "cf_sign_in": respx.post(f"{BASE_URL}/store/cloudflare-accounts/sign-in").mock(
            return_value=httpx.Response(
                200,
                json={"authorize_url": "https://dash.cloudflare.com/oauth2/auth?x=1"},
            )
        ),
        "cf_delete": respx.delete(f"{BASE_URL}/store/cloudflare-accounts/{CF}").mock(
            return_value=httpx.Response(204)
        ),
        "ce_query": respx.post(
            f"{BASE_URL}/integrations/companyenrich/{CONN}/query"
        ).mock(return_value=httpx.Response(200, json=ENRICH)),
        "ce_contact": respx.post(
            f"{BASE_URL}/integrations/companyenrich/{CONN}/enrich-contact"
        ).mock(
            return_value=httpx.Response(
                200,
                json={
                    "data": {"name": "Acme"},
                    "contact": {"id": CONTACT, "email": "lead@acme.com"},
                    "updated_fields": ["company", "custom_fields.companyenrich_domain"],
                },
            )
        ),
    }


def _assert_bulk(result) -> None:
    assert result.succeeded == 1
    assert result.failed == 1
    assert result.results[1].code == "empty_step_body"
    assert result.results[0].ok is True


def _assert_domain(domain) -> None:
    assert domain.connection is not None
    assert domain.connection.method == "cloudflare"
    assert domain.connection.dns_provider is not None
    assert domain.connection.dns_provider.connect == "cloudflare"
    assert domain.connection.records_check is not None
    assert domain.connection.records_check.missing == 2
    assert domain.parent_domain is None
    assert "parent_domain" not in (domain.model_extra or {})


@respx.mock
def test_misc_sync(client: Warmbly) -> None:
    r = _routes()

    _assert_bulk(
        client.campaigns.bulk_start(campaign_ids=[CAMPAIGN], acknowledge_list_risk=True)
    )
    assert _body(r["bulk_start"]) == {
        "campaign_ids": [CAMPAIGN],
        "acknowledge_list_risk": True,
    }
    assert r["bulk_start"].calls.last.request.headers.get("Idempotency-Key")
    client.campaigns.bulk_start(campaign_ids=[CAMPAIGN])
    assert _body(r["bulk_start"]) == {"campaign_ids": [CAMPAIGN]}
    _assert_bulk(client.campaigns.bulk_stop(campaign_ids=[CAMPAIGN]))
    assert _body(r["bulk_stop"]) == {"campaign_ids": [CAMPAIGN]}
    _assert_bulk(client.campaigns.bulk_delete(campaign_ids=[CAMPAIGN]))
    assert _body(r["bulk_delete"]) == {"campaign_ids": [CAMPAIGN]}

    _assert_bulk(
        client.campaigns.bulk_pause_leads(
            CAMPAIGN,
            contact_ids=[CONTACT],
            until="2026-12-24T17:00:00Z",
            reason="Holidays",
        )
    )
    assert _body(r["pause"]) == {
        "contact_ids": [CONTACT],
        "until": "2026-12-24T17:00:00Z",
        "reason": "Holidays",
    }
    client.campaigns.bulk_pause_leads(CAMPAIGN, contact_ids=[CONTACT], until=None)
    assert _body(r["pause"]) == {"contact_ids": [CONTACT], "until": None}
    _assert_bulk(client.campaigns.bulk_resume_leads(CAMPAIGN, contact_ids=[CONTACT]))
    assert _body(r["resume"]) == {"contact_ids": [CONTACT]}

    step = client.campaigns.create_step(CAMPAIGN)
    assert _body(r["create_step"]) is None
    assert step.subject == "Following up"
    client.campaigns.create_step(CAMPAIGN, subject="Hi", wait_after=2)
    assert _body(r["create_step"]) == {"subject": "Hi", "wait_after": 2}

    appended = client.campaigns.append_step(
        CAMPAIGN, subject="Following up", body_plain="Hi {{.FirstName}}"
    )
    assert _body(r["append"]) == {
        "subject": "Following up",
        "body_plain": "Hi {{.FirstName}}",
    }
    assert appended.wait_after == 3
    client.campaigns.append_step(CAMPAIGN)
    assert _body(r["append"]) is None

    first = client.campaigns.reorder_steps(CAMPAIGN, step_ids=["s2", "s1"])
    assert _body(r["reorder"]) == {"step_ids": ["s2", "s1"]}
    assert first.id == STEP["id"]

    message = client.contacts.retrieve_email(CONTACT, TASK)
    assert message.subject == "Quick question"
    assert message.from_ == ["ada@send.example.com"]
    assert message.reply_to == ["replies@example.com"]
    assert message.body_html == "<p>Hi Lead</p>"

    waiting = list(
        client.unibox.waiting_on_me(
            limit=20,
            email_ids=["e1", "e2"],
            unseen=True,
            automated=False,
            campaign_id=CAMPAIGN,
        )
    )
    params = r["waiting"].calls.last.request.url.params
    assert params["limit"] == "20"
    assert params["email_ids"] == "e1,e2"
    assert params["unseen"] == "true"
    assert params["automated"] == "false"
    assert params["campaign_id"] == CAMPAIGN
    assert "folder" not in params
    assert waiting[0].has_unread is True
    assert waiting[0].snippet == "Sounds good"

    assert (
        client.outreach.merge_settings(
            settings={"inbox_tagging": {"hold_on_not_now": True}}
        )
        is None
    )
    assert _body(r["merge"]) == {
        "settings": {"inbox_tagging": {"hold_on_not_now": True}}
    }
    assert client.outreach.settings().inbox_tagging == {"hold_on_not_now": True}

    _assert_domain(
        client.store.connect_domain(
            domain="acme.com", method="cloudflare", cloudflare_account_id=CF
        )
    )
    assert _body(r["connect"]) == {
        "domain": "acme.com",
        "method": "cloudflare",
        "cloudflare_account_id": CF,
    }
    client.store.connect_domain(domain="acme.com", method="nameservers")
    assert _body(r["connect"]) == {"domain": "acme.com", "method": "nameservers"}

    lookup = client.store.lookup_domain(domain="acme.com")
    assert r["lookup"].calls.last.request.url.params["domain"] == "acme.com"
    assert lookup.recommended_method == "cloudflare"
    assert lookup.existing_id == DOMAIN
    assert lookup.dns_provider is not None and lookup.dns_provider.name == "Cloudflare"
    assert lookup.nameservers[1] == "bob.ns.cloudflare.com"

    _assert_domain(
        client.store.change_domain_connection(
            DOMAIN, method="cloudflare", cloudflare_account_id=CF
        )
    )
    assert _body(r["connection"]) == {
        "method": "cloudflare",
        "cloudflare_account_id": CF,
    }
    client.store.change_domain_connection(DOMAIN, method="nameservers")
    assert _body(r["connection"]) == {"method": "nameservers"}

    accounts = list(client.store.list_cloudflare_accounts())
    assert accounts[0].account_name == "Acme Inc"
    assert accounts[0].kind == "token"
    account = client.store.connect_cloudflare_account(api_token="cf-token")
    assert _body(r["cf_connect"]) == {"api_token": "cf-token"}
    assert account.status == "active"
    sign_in = client.store.start_cloudflare_sign_in(return_to="https://app/x")
    assert _body(r["cf_sign_in"]) == {"return_to": "https://app/x"}
    assert sign_in.authorize_url.startswith("https://dash.cloudflare.com/")
    client.store.start_cloudflare_sign_in()
    assert _body(r["cf_sign_in"]) == {}
    assert client.store.disconnect_cloudflare_account(CF) is None

    result = client.integrations.company_enrich_query(
        CONN,
        operation="enrich_company",
        query={"domain": "acme.com", "expand": ["workforce"]},
        body={"pageSize": 10},
    )
    assert _body(r["ce_query"]) == {
        "operation": "enrich_company",
        "body": {"pageSize": 10},
        "query": {"domain": "acme.com", "expand": ["workforce"]},
    }
    assert result.data["id"] == "9007199254740993"
    assert result.credits_consumed == 1.5
    client.integrations.company_enrich_query(CONN, operation="count_companies")
    assert _body(r["ce_query"]) == {"operation": "count_companies"}

    enriched = client.integrations.company_enrich_contact(
        CONN, contact_id=CONTACT, kind="company", overwrite=True
    )
    assert _body(r["ce_contact"]) == {
        "contact_id": CONTACT,
        "kind": "company",
        "overwrite": True,
    }
    assert enriched.updated_fields == ["company", "custom_fields.companyenrich_domain"]
    assert enriched.contact is not None and enriched.contact.email == "lead@acme.com"
    assert enriched.credits_consumed is None


@pytest.mark.anyio
@respx.mock
async def test_misc_async(aclient: AsyncWarmbly) -> None:
    r = _routes()

    _assert_bulk(
        await aclient.campaigns.bulk_start(
            campaign_ids=[CAMPAIGN], acknowledge_list_risk=False
        )
    )
    assert _body(r["bulk_start"]) == {
        "campaign_ids": [CAMPAIGN],
        "acknowledge_list_risk": False,
    }
    _assert_bulk(await aclient.campaigns.bulk_stop(campaign_ids=[CAMPAIGN]))
    _assert_bulk(await aclient.campaigns.bulk_delete(campaign_ids=[CAMPAIGN]))
    assert _body(r["bulk_delete"]) == {"campaign_ids": [CAMPAIGN]}
    _assert_bulk(
        await aclient.campaigns.bulk_pause_leads(
            CAMPAIGN, contact_ids=[CONTACT], reason="Busy"
        )
    )
    assert _body(r["pause"]) == {"contact_ids": [CONTACT], "reason": "Busy"}
    _assert_bulk(
        await aclient.campaigns.bulk_resume_leads(CAMPAIGN, contact_ids=[CONTACT])
    )

    await aclient.campaigns.create_step(CAMPAIGN, name="Step 2")
    assert _body(r["create_step"]) == {"name": "Step 2"}
    appended = await aclient.campaigns.append_step(CAMPAIGN, thread_reply=True)
    assert _body(r["append"]) == {"thread_reply": True}
    assert appended.kind == "email"
    await aclient.campaigns.reorder_steps(CAMPAIGN, step_ids=["s1"])
    assert _body(r["reorder"]) == {"step_ids": ["s1"]}

    message = await aclient.contacts.retrieve_email(CONTACT, TASK)
    assert message.to == ["lead@example.org"]

    waiting = [m async for m in aclient.unibox.waiting_on_me(tag_ids=["t1"])]
    assert r["waiting"].calls.last.request.url.params["tag_ids"] == "t1"
    assert waiting[0].thread_id == "thr-10"

    await aclient.outreach.merge_settings(settings={"preflight": {"enabled": False}})
    assert _body(r["merge"]) == {"settings": {"preflight": {"enabled": False}}}

    _assert_domain(
        await aclient.store.connect_domain(
            domain="acme.com", method="cloudflare", cloudflare_account_id=CF
        )
    )
    lookup = await aclient.store.lookup_domain(domain="acme.com")
    assert lookup.domain == "acme.com"
    _assert_domain(
        await aclient.store.change_domain_connection(DOMAIN, method="nameservers")
    )
    accounts = [a async for a in aclient.store.list_cloudflare_accounts()]
    assert accounts[0].id == CF
    assert (await aclient.store.connect_cloudflare_account(api_token="t")).id == CF
    sign_in = await aclient.store.start_cloudflare_sign_in()
    assert sign_in.authorize_url
    assert await aclient.store.disconnect_cloudflare_account(CF) is None

    result = await aclient.integrations.company_enrich_query(
        CONN, operation="search_companies", body={"query": "acme"}
    )
    assert _body(r["ce_query"]) == {
        "operation": "search_companies",
        "body": {"query": "acme"},
    }
    assert result.data["name"] == "Acme"
    enriched = await aclient.integrations.company_enrich_contact(
        CONN, contact_id=CONTACT, kind="person"
    )
    assert _body(r["ce_contact"]) == {"contact_id": CONTACT, "kind": "person"}
    assert enriched.updated_fields[0] == "company"
