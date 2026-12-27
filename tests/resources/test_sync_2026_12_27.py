"""Sender sharing, external replies, guarded writes, reply history and the
fields added on the server by 2026-12-27, sync and async."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass
from typing import Any

import httpx
import pytest
import respx

from warmbly import AsyncWarmbly, ErrorCode, Warmbly
from warmbly.resources.campaigns import CampaignLeadHoldRead, LeadHold
from warmbly.resources.emails import MailboxGrant, SendLifecycleState
from warmbly.resources.social import (
    SocialAccountBilling,
    SocialConnectQuote,
    SocialLinkStart,
    SocialPrice,
)
from warmbly.resources.store import StoreStatus

BASE_URL = "https://api.warmbly.com/v1"

CAMPAIGN = "8f1d6b2e-2b7a-4c9e-9a1f-0e6d4c3b2a10"
CONTACT = "3a5e9c71-4f2b-4d88-9a0c-1b7e5d2f6c34"
OTHER = "b61c0e84-2d9f-4a57-8e3b-6f0a1c2d4e59"
STRANGER = "0d2a7f10-5c3e-4b9a-8e61-2f4d9c0b7a18"
MAILBOX = "e0e0e0e0-0000-4000-8000-000000000002"
REPLY = "c4c4c4c4-0000-4000-8000-000000000003"
MESSAGE = "a1a1a1a1-0000-4000-8000-000000000009"
PARENT = "a1a1a1a1-0000-4000-8000-000000000008"
STEP = "7e3b0000-0000-4000-8000-000000000001"
VARIANT = "7e3b0000-0000-4000-8000-000000000002"
DRAFT = "d1d1d1d1-0000-4000-8000-000000000004"
SEGMENT = "5e5e5e5e-0000-4000-8000-000000000005"
AT = "2026-12-26T09:00:00Z"
# A microsecond stamp must go back byte for byte, or the guard never matches.
SINCE = "2026-12-20T09:14:00.123456Z"
REVISION = "2026-12-18T09:30:12.418023Z"

HOLD = {"since": SINCE, "source": "manual", "reason": "On holiday"}
BULK = {"succeeded": 1, "failed": 0, "results": [{"id": CONTACT, "ok": True}]}
LEAD_HOLD = {"campaign_id": CAMPAIGN, "contact_id": CONTACT, "hold": HOLD}

ESP_RULES = {
    "microsoft": {"action": "only", "senders": ["microsoft"], "daily_limit": 50},
    "yahoo": {"action": "skip"},
}
SHARING = {
    "priority": "high",
    "allocation_mode": "reserved",
    "allocation_weight": 0,
    "reserved_slots": 12,
}
SETTINGS = {
    **SHARING,
    "exclude_contacted": True,
    "max_per_company": 1,
    "esp_rules": ESP_RULES,
}
CAMPAIGN_ROW = {"id": CAMPAIGN, "name": "Q1", "status": "draft", **SETTINGS}

CAPACITY = {
    "senders": [
        {
            "account_id": MAILBOX,
            "email": "ada@send.example.com",
            "daily_cap": 40,
            "sent_today": 10,
            "remaining": 30,
            "warmup_sent": 5,
            "reason": "",
            "campaigns": [
                {
                    "campaign_id": CAMPAIGN,
                    "name": "Q1",
                    **SHARING,
                    "sent_today": 6,
                    "expected_today": 20,
                    "previous_expected_today": 14,
                    "remaining": 14,
                    "follow_ups": 3,
                    "reason": "Reserved slots",
                    "next_at": AT,
                }
            ],
            "queue": [
                {
                    "campaign_id": CAMPAIGN,
                    "name": "Q1",
                    "action": "follow_up",
                    "at": AT,
                }
            ],
        }
    ]
}

HOLDS = {
    "campaign_id": CAMPAIGN,
    "results": [
        {"contact_id": CONTACT, "lead": True, "hold": HOLD},
        {"contact_id": OTHER, "lead": True},
        {"contact_id": STRANGER, "lead": False},
    ],
}

PREVIEW = {
    "subject": "Hi",
    "body_html": "<p>Hi</p>",
    "body_plain": "Hi",
    "errors": [],
    "unresolved": [],
    "ai_blocks": [{"id": "b1", "name": "Opener", "written": True}],
    "lead": True,
    "personalized": True,
    "saved_copy": True,
    "variant_id": VARIANT,
    "missing": ["company"],
}

HISTORY = {
    "messages": [
        {
            "id": PARENT,
            "from": "Lead <lead@example.org>",
            "date": AT,
            "body_plain": "Sounds good",
        }
    ],
    "notice": "limited",
}

SEND = {"task_id": "5b6c7d8e-9f0a-4b1c-8d2e-3f4a5b6c7d8e", "status": "queued"}
IMPORT = {"id": REPLY, "status": "draft", "updated_at": REVISION}
DRY_RUN: dict[str, Any] = {"trace": []}
CONNECTED = {"mailbox": {"id": MAILBOX, "email": "ada@example.com"}, "warmup_note": ""}
SERVER = {"host": "mail.example.com", "port": 465, "username": "a", "password": "b"}
CONNECTION = {"id": REPLY, "vendor": "graphkit"}


@dataclass
class Case:
    id: str
    call: Callable[[Any], Any]
    method: str
    path: str
    response: Any
    check: Callable[[Any], None]
    query: dict[str, str] | None = None
    body: Any = None


def _campaign(c: Any) -> None:
    assert c.id == CAMPAIGN
    for key, value in SETTINGS.items():
        assert getattr(c, key) == value
    assert not c.model_extra


def _capacity(cap: Any) -> None:
    sender = cap.senders[0]
    assert (sender.account_id, sender.email) == (MAILBOX, "ada@send.example.com")
    assert (sender.daily_cap, sender.sent_today, sender.remaining) == (40, 10, 30)
    assert sender.warmup_sent == 5
    row = sender.campaigns[0]
    assert (row.campaign_id, row.priority) == (CAMPAIGN, "high")
    assert (row.allocation_mode, row.reserved_slots) == ("reserved", 12)
    assert (row.expected_today, row.previous_expected_today) == (20, 14)
    assert (row.follow_ups, row.next_at) == (3, AT)
    assert sender.queue[0].action == "follow_up"
    assert sender.queue[0].at == AT
    for model in (cap, sender, row, sender.queue[0]):
        assert not model.model_extra


def _holds(holds: Any) -> None:
    held, free, stranger = holds.results
    assert holds.campaign_id == CAMPAIGN
    assert held.lead is True
    assert (held.hold.since, held.hold.source) == (SINCE, "manual")
    assert (free.lead, free.hold) == (True, None)
    assert (stranger.contact_id, stranger.lead) == (STRANGER, False)


def _hold(result: Any) -> None:
    assert result.contact_id == CONTACT
    assert (result.hold.since, result.hold.reason) == (SINCE, "On holiday")


def _bulk(result: Any) -> None:
    assert result.succeeded == 1
    assert result.results[0].ok is True


def _changed(result: Any) -> None:
    assert result.changed == 1


def _preview(preview: Any) -> None:
    assert preview.ai_blocks[0].name == "Opener"
    assert preview.ai_blocks[0].written is True
    assert (preview.lead, preview.personalized, preview.saved_copy) == (True,) * 3
    assert (preview.variant_id, preview.missing) == (VARIANT, ["company"])
    assert not preview.model_extra


def _history(history: Any) -> None:
    message = history.messages[0]
    assert (message.id, message.date) == (PARENT, AT)
    assert message.from_ == "Lead <lead@example.org>"
    assert message.body_plain == "Sounds good"
    assert history.notice == "limited"
    assert not message.model_extra


def _test_email(sent: Any) -> None:
    assert (sent.step_id, sent.contact_id) == (STEP, CONTACT)
    assert not sent.model_extra


def _segments(result: Any) -> None:
    assert result.data[0].segment_id == SEGMENT


def _sent(result: Any) -> None:
    assert result.task_id == SEND["task_id"]


def _message(message: Any) -> None:
    assert (message.id, message.from_) == (MESSAGE, ["lead@example.org"])


def _import(imp: Any) -> None:
    assert (imp.id, imp.updated_at) == (REPLY, REVISION)


def _estimate(est: Any) -> None:
    assert est.recipients == 10


def _dry_run(run: Any) -> None:
    assert run.to_dict()["trace"] == []


def _connected(result: Any) -> None:
    assert result.mailbox.id == MAILBOX


def _connection(result: Any) -> None:
    assert (result.id, result.vendor) == (REPLY, "graphkit")


LEAD = f"/campaigns/{CAMPAIGN}/leads/{CONTACT}"
BULK_LEADS = f"/campaigns/{CAMPAIGN}/leads/bulk"
REVIEWED = [
    CampaignLeadHoldRead(contact_id=CONTACT, lead=True, hold=LeadHold(**HOLD)),
    CampaignLeadHoldRead(contact_id=OTHER, lead=True),
]
EXPECTED = [
    {"contact_id": CONTACT, "hold": HOLD},
    {"contact_id": OTHER, "hold": None},
]

CASES = [
    Case(
        "create",
        lambda c: c.campaigns.create(name="Q1", **SETTINGS),
        "POST",
        "/campaigns",
        CAMPAIGN_ROW,
        _campaign,
        body={"name": "Q1", **SETTINGS},
    ),
    Case(
        "update",
        lambda c: c.campaigns.update(CAMPAIGN, **SETTINGS),
        "PATCH",
        f"/campaigns/{CAMPAIGN}",
        CAMPAIGN_ROW,
        _campaign,
        body=SETTINGS,
    ),
    Case(
        "estimate",
        lambda c: c.campaigns.estimate(campaign_id=CAMPAIGN, **SHARING),
        "POST",
        "/campaigns-estimate",
        {"recipients": 10},
        _estimate,
        body={"segment_ids": [], "campaign_id": CAMPAIGN, **SHARING},
    ),
    Case(
        "sender_capacity",
        lambda c: c.campaigns.sender_capacity(account_id=MAILBOX),
        "GET",
        "/campaigns/sender-capacity",
        CAPACITY,
        _capacity,
        query={"account_id": MAILBOX},
    ),
    Case(
        "sender_capacity_preview",
        lambda c: c.campaigns.sender_capacity(campaign_id=CAMPAIGN, **SHARING),
        "GET",
        "/campaigns/sender-capacity",
        CAPACITY,
        _capacity,
        query={"campaign_id": CAMPAIGN} | {k: str(v) for k, v in SHARING.items()},
    ),
    Case(
        "lead_hold_effective",
        lambda c: c.campaigns.lead_hold(CAMPAIGN, CONTACT, effective=True),
        "GET",
        f"{LEAD}/hold",
        LEAD_HOLD,
        _hold,
        query={"effective": "true"},
    ),
    Case(
        "pause_only_if_unheld",
        lambda c: c.campaigns.pause_lead(CAMPAIGN, CONTACT, only_if_unheld=True),
        "POST",
        f"{LEAD}/pause",
        LEAD_HOLD,
        _hold,
        body={"only_if_unheld": True},
    ),
    Case(
        "resume_expected_model",
        lambda c: c.campaigns.resume_lead(
            CAMPAIGN, CONTACT, expected_hold=LeadHold(**HOLD)
        ),
        "POST",
        f"{LEAD}/resume",
        LEAD_HOLD,
        _hold,
        body={"expected_hold": HOLD},
    ),
    Case(
        "resume_expected_mapping",
        lambda c: c.campaigns.resume_lead(CAMPAIGN, CONTACT, expected_hold=HOLD),
        "POST",
        f"{LEAD}/resume",
        LEAD_HOLD,
        _hold,
        body={"expected_hold": HOLD},
    ),
    Case(
        "bulk_lead_holds",
        lambda c: c.campaigns.bulk_lead_holds(
            CAMPAIGN, contact_ids=[CONTACT, OTHER, STRANGER]
        ),
        "POST",
        f"{BULK_LEADS}/holds",
        HOLDS,
        _holds,
        body={"contact_ids": [CONTACT, OTHER, STRANGER]},
    ),
    Case(
        "bulk_pause_guarded",
        lambda c: c.campaigns.bulk_pause_leads(
            CAMPAIGN, expected_holds=REVIEWED, until=AT, reason="Holiday"
        ),
        "POST",
        f"{BULK_LEADS}/pause",
        BULK,
        _bulk,
        body={"expected_holds": EXPECTED, "until": AT, "reason": "Holiday"},
    ),
    Case(
        "bulk_resume_guarded_mappings",
        lambda c: c.campaigns.bulk_resume_leads(CAMPAIGN, expected_holds=EXPECTED),
        "POST",
        f"{BULK_LEADS}/resume",
        BULK,
        _bulk,
        body={"expected_holds": EXPECTED},
    ),
    Case(
        "record_external_reply",
        lambda c: c.campaigns.record_external_reply(
            CAMPAIGN, CONTACT, source="sms", note="Call Friday", stop_scope="all_active"
        ),
        "POST",
        f"{LEAD}/external-reply",
        {"changed": 1},
        _changed,
        body={"source": "sms", "note": "Call Friday", "stop_scope": "all_active"},
    ),
    Case(
        "bulk_record_external_replies",
        lambda c: c.campaigns.bulk_record_external_replies(
            CAMPAIGN, contact_ids=[CONTACT], source="phone"
        ),
        "POST",
        f"{BULK_LEADS}/external-reply",
        {"changed": 1},
        _changed,
        body={"source": "phone", "contact_ids": [CONTACT]},
    ),
    Case(
        "undo_external_reply",
        lambda c: c.campaigns.undo_external_reply(CAMPAIGN, CONTACT, REPLY),
        "DELETE",
        f"{LEAD}/external-reply/{REPLY}",
        {"changed": 1},
        _changed,
    ),
    Case(
        "set_initial_segments",
        lambda c: c.campaigns.set_segments(CAMPAIGN, initial_segment_ids=[SEGMENT]),
        "PUT",
        f"/campaigns/{CAMPAIGN}/segments",
        {"data": [{"segment_id": SEGMENT}], "added": 4},
        _segments,
        body={"initial_segment_ids": [SEGMENT]},
    ),
    Case(
        "test_email_guarded",
        lambda c: c.campaigns.send_test_email(
            CAMPAIGN,
            account_id=MAILBOX,
            recipient="you@example.com",
            step_id=STEP,
            contact_id=CONTACT,
            expected_attachment_ids=[],
        ),
        "POST",
        f"/campaigns/{CAMPAIGN}/test-email",
        {
            "message": "test email sent",
            "recipient": "you@example.com",
            "subject": "Hi",
            "account_id": MAILBOX,
            "step_id": STEP,
            "contact_id": CONTACT,
        },
        _test_email,
        body={
            "account_id": MAILBOX,
            "recipient": "you@example.com",
            "step_id": STEP,
            "contact_id": CONTACT,
            "expected_attachment_ids": [],
        },
    ),
    Case(
        "preview_saved_copy",
        lambda c: c.campaigns.preview_template(
            campaign_id=CAMPAIGN, step_id=STEP, contact_id=CONTACT, saved_copy=True
        ),
        "POST",
        "/campaign-template-preview",
        PREVIEW,
        _preview,
        body={
            "campaign_id": CAMPAIGN,
            "step_id": STEP,
            "contact_id": CONTACT,
            "saved_copy": True,
        },
    ),
    Case(
        "unibox_peek",
        lambda c: c.unibox.retrieve(MESSAGE, mark_seen=False),
        "GET",
        f"/unibox/{MESSAGE}",
        {"id": MESSAGE, "from": ["lead@example.org"]},
        _message,
        query={"mark_seen": "false"},
    ),
    Case(
        "reply_history",
        lambda c: c.unibox.reply_history(MESSAGE),
        "GET",
        f"/unibox/{MESSAGE}/reply-history",
        HISTORY,
        _history,
    ),
    Case(
        "reply_quoted",
        lambda c: c.unibox.reply(
            email_account_id=MAILBOX,
            to=["lead@example.org"],
            subject="Re: Hi",
            body_plain="Great",
            thread_id="thr-9",
            quote_message_id=MESSAGE,
            quote_history_ids=(PARENT,),
        ),
        "POST",
        "/unibox/reply",
        SEND,
        _sent,
        body={
            "email_account_id": MAILBOX,
            "to": ["lead@example.org"],
            "subject": "Re: Hi",
            "body_plain": "Great",
            "thread_id": "thr-9",
            "quote_message_id": MESSAGE,
            "quote_history_ids": [PARENT],
        },
    ),
    Case(
        "forward",
        lambda c: c.unibox.reply(
            email_account_id=MAILBOX,
            to=["boss@example.org"],
            subject="Fwd: Hi",
            forward_message_id=MESSAGE,
        ),
        "POST",
        "/unibox/reply",
        SEND,
        _sent,
        body={
            "email_account_id": MAILBOX,
            "to": ["boss@example.org"],
            "subject": "Fwd: Hi",
            "forward_message_id": MESSAGE,
        },
    ),
    Case(
        "approve_expected_subject",
        lambda c: c.unibox.approve_agent_draft(
            DRAFT, body="Great", expected_subject=""
        ),
        "POST",
        f"/unibox/agent-drafts/{DRAFT}/approve",
        SEND,
        _sent,
        body={"body": "Great", "expected_subject": ""},
    ),
    Case(
        "save_import_draft_guarded",
        lambda c: c.contacts.save_import_draft(
            REPLY, dedup="skip", expected_updated_at=REVISION
        ),
        "PATCH",
        f"/contacts/imports/{REPLY}",
        IMPORT,
        _import,
        body={"dedup": "skip", "expected_updated_at": REVISION},
    ),
    Case(
        "start_import_guarded",
        lambda c: c.contacts.start_import(REPLY, expected_updated_at=REVISION),
        "POST",
        f"/contacts/imports/{REPLY}/start",
        IMPORT,
        _import,
        body={"expected_updated_at": REVISION},
    ),
    Case(
        "automation_test_guarded",
        lambda c: c.automations.test(REPLY, expected_updated_at=REVISION),
        "POST",
        f"/automations/{REPLY}/test",
        DRY_RUN,
        _dry_run,
        body={"expected_updated_at": REVISION},
    ),
    Case(
        "connect_smtp_warmup_days",
        lambda c: c.emails.connect_smtp_imap(
            email="ada@example.com", smtp=SERVER, imap=SERVER, warmup_days=31
        ),
        "POST",
        "/emails/connect/smtp-imap",
        CONNECTED,
        _connected,
        body={
            "email": "ada@example.com",
            "smtp": SERVER,
            "imap": SERVER,
            "warmup_days": 31,
        },
    ),
    Case(
        "complete_graphkit_auto_add",
        lambda c: c.emails.complete_graphkit_vendor_link(
            session_id="s1", auto_add=False
        ),
        "POST",
        "/emails/vendors/graphkit/link/complete",
        CONNECTION,
        _connection,
        body={"session_id": "s1", "auto_add": False},
    ),
]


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


def _mock(case: Case) -> respx.Route:
    return respx.route(method=case.method, url=f"{BASE_URL}{case.path}").mock(
        return_value=httpx.Response(200, json=case.response)
    )


def _assert_request(case: Case, route: respx.Route) -> None:
    assert route.call_count == 1
    req = route.calls.last.request
    assert dict(req.url.params) == (case.query or {})
    if case.body is None:
        assert req.content == b""
    else:
        assert json.loads(req.content) == case.body
    if case.method == "POST":
        assert req.headers["Idempotency-Key"]


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
@respx.mock
def test_call(client: Warmbly, case: Case) -> None:
    route = _mock(case)
    result = case.call(client)
    _assert_request(case, route)
    case.check(result)


@pytest.mark.anyio
@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
@respx.mock
async def test_call_async(aclient: AsyncWarmbly, case: Case) -> None:
    route = _mock(case)
    result = await case.call(aclient)
    _assert_request(case, route)
    case.check(result)


THREAD_ROW = {
    "id": MESSAGE,
    "email_id": MAILBOX,
    "thread_id": "thr-9",
    "from_addr": ["lead@example.org"],
    "to_addr": ["ada@send.example.com"],
    "subject": "Re: Hi",
    "snippet": "Sounds good",
    "internal_date": AT,
    "seen": True,
    "message_count": 0,
    "has_unread": False,
    "labels": [],
    "answers_mailbox_id": MAILBOX,
    "sent_copy": False,
    "message_id": "<abc@example.org>",
    "reply_parent_id": PARENT,
    "cc": ["cc@example.org"],
    "reply_to": ["replies@example.org"],
    "exclude_from_reply": True,
    "campaign_id": CAMPAIGN,
}


def _assert_thread_row(row: Any) -> None:
    for key, value in THREAD_ROW.items():
        assert getattr(row, key) == value
    assert not row.model_extra


STATE = {
    "campaign_id": CAMPAIGN,
    "lead_status": "skipped",
    "external_reply": {
        "id": REPLY,
        "source": "linkedin",
        "note": "Asked for a call",
        "stop_scope": "campaign",
        "recorded_by": "Ada",
        "recorded_at": AT,
    },
}


def _assert_state(state: Any) -> None:
    reply = state.external_reply
    assert state.lead_status == "skipped"
    assert (reply.id, reply.source, reply.note) == (
        REPLY,
        "linkedin",
        "Asked for a call",
    )
    assert (reply.stop_scope, reply.recorded_by) == ("campaign", "Ada")
    assert reply.recorded_at == AT


TOOL = {
    "name": "start_campaign",
    "description": "Start a campaign. Execution: blocked.",
    "input_schema": {"type": "object"},
    "execution": "blocked",
    "risk": "send",
}
LISTS = [
    ("/unibox/thread", lambda c: c.unibox.thread(thread_id="thr-9"), THREAD_ROW),
    (
        f"/contacts/{CONTACT}/campaigns",
        lambda c: c.contacts.list_campaigns(CONTACT),
        STATE,
    ),
    ("/ai/tools", lambda c: c.ai_tools.list(), TOOL),
    (
        "/unibox/agent-drafts",
        lambda c: c.unibox.list_agent_drafts(),
        {"id": DRAFT, "status": "pending", "automatic_reply": "interested"},
    ),
]


def _assert_listed(path: str, row: Any) -> None:
    if path == "/unibox/thread":
        _assert_thread_row(row)
    elif path == "/ai/tools":
        assert (row.risk, row.execution) == ("send", "blocked")
        assert not row.model_extra
    elif path == "/unibox/agent-drafts":
        assert row.automatic_reply == "interested"
    else:
        _assert_state(row)


@pytest.mark.parametrize(("path", "call", "row"), LISTS, ids=[p for p, _, _ in LISTS])
@respx.mock
def test_listed_shapes(client: Warmbly, path: str, call: Any, row: Any) -> None:
    respx.get(f"{BASE_URL}{path}").mock(
        return_value=httpx.Response(200, json={"data": [row]})
    )
    rows = list(call(client))
    assert len(rows) == 1
    _assert_listed(path, rows[0])


@pytest.mark.anyio
@pytest.mark.parametrize(("path", "call", "row"), LISTS, ids=[p for p, _, _ in LISTS])
@respx.mock
async def test_listed_shapes_async(
    aclient: AsyncWarmbly, path: str, call: Any, row: Any
) -> None:
    respx.get(f"{BASE_URL}{path}").mock(
        return_value=httpx.Response(200, json={"data": [row]})
    )
    rows = [r async for r in call(aclient)]
    assert len(rows) == 1
    _assert_listed(path, rows[0])


@respx.mock
def test_send_plan_reports_demand_and_provider_limit(client: Warmbly) -> None:
    respx.get(f"{BASE_URL}/campaigns/{CAMPAIGN}/send-plan").mock(
        return_value=httpx.Response(
            200,
            json={
                "leads": {"waiting_on_provider_limit": 7},
                "mailboxes": [
                    {
                        "id": MAILBOX,
                        "graduation": {"days_to_full_cap": -1},
                        "demand": {
                            "room": 30,
                            "follow_ups": 3,
                            "new_leads": 11,
                            "follow_at": AT,
                            "new_at": AT,
                            "follow_schedule": [{"at": AT, "through": 2}],
                        },
                    }
                ],
            },
        )
    )
    plan = client.campaigns.send_plan(CAMPAIGN)
    assert plan.leads is not None
    assert plan.leads.waiting_on_provider_limit == 7
    demand = plan.mailboxes[0].demand
    assert demand is not None
    assert (demand.room, demand.follow_ups, demand.new_leads) == (30, 3, 11)
    assert (demand.follow_at, demand.new_at) == (AT, AT)
    assert (demand.follow_schedule[0].at, demand.follow_schedule[0].through) == (AT, 2)
    assert demand.new_schedule == []


@respx.mock
def test_suppressions_report_unchanged(client: Warmbly) -> None:
    respx.post(f"{BASE_URL}/suppressions").mock(
        return_value=httpx.Response(
            200, json={"added": 1, "skipped": [], "unchanged": 2}
        )
    )
    result = client.suppressions.add(entries=["Jane <jane@acme.com>"])
    assert (result.added, result.unchanged) == (1, 2)


def test_shapes_read_their_new_fields() -> None:
    status = StoreStatus.model_validate(
        {
            "next_bundle": {
                "charge_on": AT,
                "mailboxes": 3,
                "auto_reload_enabled": True,
                "social_seats": 0,
                "amount_micros": 9000000,
            },
            "next_bundle_unavailable": True,
            "mailbox_renewal_without_auto_reload": {
                "lead_days": 3,
                "min_card_charge_micros": 5000000,
            },
        }
    )
    assert status.next_bundle is not None
    assert status.next_bundle.auto_reload_enabled is True
    assert status.next_bundle_unavailable is True
    terms = status.mailbox_renewal_without_auto_reload
    assert terms is not None
    assert (terms.lead_days, terms.min_card_charge_micros) == (3, 5000000)
    assert not status.model_extra

    lifecycle = SendLifecycleState.model_validate(
        {"state": "active", "advisor_cap": 0, "advisor_reason": "Spam placement"}
    )
    assert (lifecycle.advisor_cap, lifecycle.advisor_reason) == (0, "Spam placement")
    assert MailboxGrant.model_validate({"covers_tenant": True}).covers_tenant is True
    assert SocialPrice.model_validate({"included_accounts": 5}).included_accounts == 5
    assert SocialAccountBilling.model_validate({"included": True}).included is True
    assert SocialConnectQuote.model_validate({"included": True}).included is True
    assert SocialLinkStart.model_validate({"session_id": "s1"}).session_id == "s1"


@pytest.mark.parametrize(
    "code",
    [
        "automation_changed",
        "campaign_segments_not_initial",
        "contact_import_draft_changed",
        "dns_record_limit",
        "dns_root_cname",
        "draft_changed",
        "lead_already_held",
        "lead_hold_changed",
        "lead_hold_not_resumable",
        "mailbox_credentials_missing",
        "store_change_refused",
        "test_attachments_changed",
    ],
)
def test_new_error_codes(code: str) -> None:
    assert getattr(ErrorCode, code.upper()) == code


def test_provider_skipped_diagnostic() -> None:
    assert ErrorCode.DIAG_PROVIDER_SKIPPED == "PROVIDER_SKIPPED"
