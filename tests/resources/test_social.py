"""Tests for the ``social`` resource and the campaign social senders, sync and async.

Payloads are shaped like the Go structs behind ``/v1/social`` in
``internal/app/social`` and ``internal/pkg/graphkit``, so each test also checks
that the parsed attributes are populated rather than left in the extras.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
import respx

from warmbly import AsyncWarmbly, Warmbly
from warmbly._exceptions import ErrorCode
from warmbly.gateway import EVENT_PERMISSIONS, GatewayEvent
from warmbly.resources.campaigns import Campaign, CampaignSocialAccounts
from warmbly.resources.contacts import Contact
from warmbly.resources.social import (
    SocialAccount,
    SocialAIQuery,
    SocialAudio,
    SocialChannels,
    SocialConnectQuote,
    SocialConnectResult,
    SocialConnectSession,
    SocialContactActivity,
    SocialConversation,
    SocialImport,
    SocialImportResult,
    SocialLinkStart,
    SocialMessage,
    SocialProfile,
    SocialQuery,
    SocialSavedSearch,
    SocialSearchCatalog,
    SocialSearchPage,
    SocialStatus,
    SocialTypeahead,
)
from warmbly.resources.store import StoreStatus
from warmbly.resources.unibox import UniboxOverview

BASE_URL = "https://api.warmbly.com/v1"
AID = "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"
CID = "2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e"
CONV = "3c4d5e6f-7a8b-4c9d-8e1f-2a3b4c5d6e7f"
MSG = "4d5e6f7a-8b9c-4d0e-9f2a-3b4c5d6e7f8a"
IMP = "5e6f7a8b-9c0d-4e1f-8a3b-4c5d6e7f8a9b"
SS = "6f7a8b9c-0d1e-4f2a-9b4c-5d6e7f8a9b0c"
CAMP = "7a8b9c0d-1e2f-4a3b-8c5d-6e7f8a9b0c1d"
SESSION = "cs_9f8e7d6c"
AUDIO = "au_12345"
TS = "2026-11-28T10:00:00Z"
QUERY = {"source": "people", "filters": {"title": [{"text": "VP Sales"}]}}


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


# -- payloads ----------------------------------------------------------------


def _status() -> dict[str, Any]:
    return {
        "available": True,
        "mode": "managed",
        "linked_workspace": {"name": "Acme GraphKit"},
        "linked_at": TS,
        "can_buy": False,
        "buy_blocked_reason": "plan_required",
        "price": {"monthly_micros": 49_000_000, "tier": "standard"},
        "acknowledgement_version": "2026-11",
        "accounts": 2,
        "metered": True,
    }


def _assert_status(s: SocialStatus) -> None:
    assert s.available is True
    assert s.mode == "managed"
    assert s.linked_workspace is not None
    assert s.linked_workspace.name == "Acme GraphKit"
    assert s.linked_at == TS
    assert s.can_buy is False
    assert s.buy_blocked_reason == "plan_required"
    assert s.price is not None
    assert s.price.monthly_micros == 49_000_000
    assert s.price.tier == "standard"
    assert s.acknowledgement_version == "2026-11"
    assert s.accounts == 2
    assert s.metered is True


def _channels() -> dict[str, Any]:
    return {
        "channels": [
            {
                "channel": "linkedin",
                "label": "LinkedIn",
                "auth_methods": ["password", "cookie"],
                "cookie_names": {"required": ["li_at"], "optional": ["li_a"]},
                "actions": ["invite", "message", "inmail"],
                "signals": ["replied", "connected"],
                "consent_required": False,
                "consent_bases": [],
                "message_max_chars": 8000,
                "comment_max_chars": 1250,
                "voice_note_max_seconds": 60,
                "voice_script_max_chars": 840,
                "invite_note_max_chars": 300,
                "inmail_subject_max_chars": 200,
                "inmail_body_max_chars": 1900,
                "reactions": ["like", "celebrate"],
                "max_post_age_days": 365,
            }
        ]
    }


def _assert_channels(c: SocialChannels) -> None:
    (li,) = c.channels
    assert li.channel == "linkedin"
    assert li.label == "LinkedIn"
    assert list(li.auth_methods) == ["password", "cookie"]
    assert li.cookie_names is not None
    assert list(li.cookie_names.required) == ["li_at"]
    assert list(li.cookie_names.optional) == ["li_a"]
    assert list(li.actions) == ["invite", "message", "inmail"]
    assert list(li.signals) == ["replied", "connected"]
    assert li.consent_required is False
    assert li.message_max_chars == 8000
    assert li.comment_max_chars == 1250
    assert li.voice_note_max_seconds == 60
    assert li.voice_script_max_chars == 840
    assert li.invite_note_max_chars == 300
    assert li.inmail_subject_max_chars == 200
    assert li.inmail_body_max_chars == 1900
    assert list(li.reactions) == ["like", "celebrate"]
    assert li.max_post_age_days == 365


def _account(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": AID,
        "channel": "linkedin",
        "status": "active",
        "status_reason": None,
        "display_name": "Ana Diaz",
        "headline": "Head of Growth",
        "avatar_url": "https://cdn.test/a.jpg",
        "profile_url": "https://www.linkedin.com/in/ana-diaz",
        "public_id": "ana-diaz",
        "licences": ["sales_navigator"],
        "limits": {"invite": 20, "message": 50},
        "weekly_limits": {"invite": 100},
        "limit_ceilings": {"invite": 40},
        "weekly_limit_ceilings": {"invite": 200},
        "capabilities": {"inmail": {"supported": False, "reason": "no credits"}},
        "voice": {"available": True},
        "working_hours": {"days": [1, 2, 3, 4, 5], "start": "09:00", "end": "17:00"},
        "timezone": "Europe/London",
        "warmup": {"enabled": True, "percent": 40, "ends_on": "2026-12-20"},
        "usage": [
            {
                "action": "invite",
                "today": 3,
                "daily_limit": 20,
                "week": 11,
                "weekly_limit": 100,
            }
        ],
        "inmail_credits": {"classic": None, "sales_navigator": 45, "recruiter": None},
        "pending_invites": 12,
        "acceptance_rate": 0.42,
        "withdraw_invites_after_days": 21,
        "billing": {
            "mode": "store",
            "monthly_micros": 49_000_000,
            "paid_through": "2026-12-28T00:00:00Z",
            "unpaid_since": None,
        },
        "connected_by": CID,
        "connected_at": TS,
        "updated_at": TS,
    }
    data.update(overrides)
    return data


def _assert_account(a: SocialAccount) -> None:
    assert a.id == AID
    assert a.channel == "linkedin"
    assert a.status == "active"
    assert a.status_reason is None
    assert a.display_name == "Ana Diaz"
    assert a.headline == "Head of Growth"
    assert a.avatar_url == "https://cdn.test/a.jpg"
    assert a.profile_url == "https://www.linkedin.com/in/ana-diaz"
    assert a.public_id == "ana-diaz"
    assert list(a.licences) == ["sales_navigator"]
    assert a.limits == {"invite": 20, "message": 50}
    assert a.weekly_limits == {"invite": 100}
    assert a.limit_ceilings == {"invite": 40}
    assert a.weekly_limit_ceilings == {"invite": 200}
    assert a.capabilities["inmail"].supported is False
    assert a.capabilities["inmail"].reason == "no credits"
    assert a.voice is not None and a.voice.available is True
    assert a.working_hours is not None
    assert list(a.working_hours.days) == [1, 2, 3, 4, 5]
    assert a.working_hours.start == "09:00"
    assert a.working_hours.end == "17:00"
    assert a.timezone == "Europe/London"
    assert a.warmup is not None
    assert a.warmup.enabled is True
    assert a.warmup.percent == 40
    assert a.warmup.ends_on == "2026-12-20"
    (u,) = a.usage
    assert (u.action, u.today, u.daily_limit, u.week, u.weekly_limit) == (
        "invite",
        3,
        20,
        11,
        100,
    )
    assert a.inmail_credits is not None
    assert a.inmail_credits.sales_navigator == 45
    assert a.inmail_credits.classic is None
    assert a.pending_invites == 12
    assert a.acceptance_rate == 0.42
    assert a.withdraw_invites_after_days == 21
    assert a.billing is not None
    assert a.billing.mode == "store"
    assert a.billing.monthly_micros == 49_000_000
    assert a.billing.paid_through == "2026-12-28T00:00:00Z"
    assert a.billing.unpaid_since is None
    assert a.connected_by == CID
    assert a.connected_at == TS
    assert a.updated_at == TS


def _quote() -> dict[str, Any]:
    return {
        "monthly_micros": 49_000_000,
        "tier": "standard",
        "due_now_micros": 49_000_000,
        "payment": {
            "balance_micros": 10_000_000,
            "from_balance_micros": 10_000_000,
            "card_charge_micros": 39_000_000,
            "balance_after_micros": 0,
            "card": {"brand": "visa", "last4": "4242"},
            "needs_payment_method": False,
            "auto_reload": None,
        },
        "free": False,
    }


def _assert_quote(q: SocialConnectQuote) -> None:
    assert q.monthly_micros == 49_000_000
    assert q.tier == "standard"
    assert q.due_now_micros == 49_000_000
    assert q.payment is not None
    assert q.payment["card_charge_micros"] == 39_000_000
    assert q.free is False


def _session(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": SESSION,
        "kind": "connect",
        "channel": "whatsapp",
        "method": "qr",
        "status": "checkpoint",
        "checkpoint": {
            "type": "qr_code",
            "delivery": None,
            "choices": [
                {
                    "id": "sms",
                    "label": "Text message",
                    "description": "Send a code by SMS",
                    "attempts_remaining": 2,
                }
            ],
            "attempts_remaining": 3,
            "last_error": None,
            "qr_code": "2@abc",
            "pairing_code": None,
            "expires_at": TS,
        },
        "can_resend": True,
        "account": None,
        "error": None,
        "expires_at": TS,
        "created_at": TS,
    }
    data.update(overrides)
    return data


def _assert_session(s: SocialConnectSession) -> None:
    assert s.id == SESSION
    assert s.kind == "connect"
    assert s.channel == "whatsapp"
    assert s.method == "qr"
    assert s.status == "checkpoint"
    assert s.checkpoint is not None
    assert s.checkpoint.type == "qr_code"
    assert s.checkpoint.qr_code == "2@abc"
    assert s.checkpoint.attempts_remaining == 3
    assert s.checkpoint.expires_at == TS
    (choice,) = s.checkpoint.choices
    assert choice.id == "sms"
    assert choice.label == "Text message"
    assert choice.description == "Send a code by SMS"
    assert choice.attempts_remaining == 2
    assert s.can_resend is True
    assert s.account is None
    assert s.error is None
    assert s.expires_at == TS
    assert s.created_at == TS


def _connect_result() -> dict[str, Any]:
    done = _session(
        status="failed",
        checkpoint=None,
        account=_account(),
        error={"code": "sign_in_failed", "message": "Bad password", "retryable": True},
    )
    return {"session": done, "charged_micros": 49_000_000}


def _assert_connect_result(r: SocialConnectResult) -> None:
    assert r.charged_micros == 49_000_000
    assert r.session is not None
    assert r.session.status == "failed"
    assert r.session.account is not None
    _assert_account(r.session.account)
    assert r.session.error is not None
    assert r.session.error.code == "sign_in_failed"
    assert r.session.error.message == "Bad password"
    assert r.session.error.retryable is True


_AUDIO = {
    "id": AUDIO,
    "duration_seconds": 42,
    "content_type": "audio/mp4",
    "created_at": TS,
}


def _assert_audio(a: SocialAudio) -> None:
    assert a.id == AUDIO
    assert a.duration_seconds == 42
    assert a.content_type == "audio/mp4"
    assert a.created_at == TS


def _person() -> dict[str, Any]:
    return {
        "provider_id": "ACoAA",
        "public_id": "jane-doe",
        "full_name": "Jane Doe",
        "first_name": "Jane",
        "last_name": "Doe",
        "headline": "VP Sales at Initech",
        "location": "Austin",
        "profile_url": "https://www.linkedin.com/in/jane-doe",
        "picture_url": "https://cdn.test/j.jpg",
        "network_distance": "2nd",
        "premium": True,
        "open_profile": False,
        "can_inmail": True,
    }


def _search_page() -> dict[str, Any]:
    return {
        "data": [
            {
                "key": "hit_1",
                "person": _person(),
                "company": {
                    "provider_id": "123",
                    "name": "Initech",
                    "industry": "Software",
                    "headcount": {"min": 51, "max": 200},
                    "location": "Austin",
                    "website": "https://initech.test",
                    "linkedin_url": "https://www.linkedin.com/company/initech",
                    "logo_url": "https://cdn.test/i.png",
                },
                "insights": {
                    "current_title": "VP Sales",
                    "current_company": "Initech",
                    "current_company_id": "123",
                    "industry": "Software",
                    "shared_connections": 4,
                    "recently_hired": False,
                    "recently_promoted": True,
                    "posted_recently": True,
                    "viewed_your_profile": False,
                    "follows_company": False,
                    "past_colleague": False,
                    "open_to_work": False,
                },
                "reach": {
                    "score": 78,
                    "level": "high",
                    "reasons": [{"code": "posted", "label": "Posted", "weight": 10}],
                },
                "warmbly": {
                    "contact_id": CID,
                    "campaigns": [{"id": CAMP, "name": "Q4", "status": "active"}],
                    "outreach": "invite_pending",
                    "company_contacts": 3,
                },
            }
        ],
        "next_cursor": "sc2",
        "total": 1200,
        "cap": 1000,
        "end_reason": None,
        "account": {"id": AID, "display_name": "Ana Diaz"},
        "usage": {"used": 5, "limit": 100, "remaining": 95, "resets_at": TS},
        "linkedin_url": "https://www.linkedin.com/sales/search/people?query=x",
    }


def _assert_search_page(p: SocialSearchPage) -> None:
    (hit,) = p.data
    assert hit.key == "hit_1"
    assert hit.person is not None
    assert hit.person.full_name == "Jane Doe"
    assert hit.person.public_id == "jane-doe"
    assert hit.person.network_distance == "2nd"
    assert hit.person.can_inmail is True
    assert hit.company is not None
    assert hit.company.name == "Initech"
    assert hit.company.headcount == {"min": 51, "max": 200}
    assert hit.company.linkedin_url == "https://www.linkedin.com/company/initech"
    assert hit.insights is not None
    assert hit.insights.current_title == "VP Sales"
    assert hit.insights.shared_connections == 4
    assert hit.insights.recently_promoted is True
    assert hit.reach is not None
    assert hit.reach.score == 78
    assert hit.reach.level == "high"
    assert hit.reach.reasons[0].code == "posted"
    assert hit.reach.reasons[0].weight == 10
    assert hit.warmbly is not None
    assert hit.warmbly.contact_id == CID
    assert hit.warmbly.campaigns[0].id == CAMP
    assert hit.warmbly.campaigns[0].name == "Q4"
    assert hit.warmbly.campaigns[0].status == "active"
    assert hit.warmbly.outreach == "invite_pending"
    assert hit.warmbly.company_contacts == 3
    assert p.next_cursor == "sc2"
    assert p.total == 1200
    assert p.cap == 1000
    assert p.end_reason is None
    assert p.account is not None
    assert p.account.id == AID
    assert p.account.display_name == "Ana Diaz"
    assert p.usage is not None
    assert (p.usage.used, p.usage.limit, p.usage.remaining) == (5, 100, 95)
    assert p.usage.resets_at == TS
    assert p.linkedin_url == "https://www.linkedin.com/sales/search/people?query=x"


def _ai_query() -> dict[str, Any]:
    return {
        "query": QUERY,
        "summary": "VP Sales in Austin",
        "changes": [
            {
                "filter": "title",
                "action": "set",
                "values": [{"id": "t1", "text": "VP Sales", "exclude": False}],
            }
        ],
        "assumptions": ["Austin means Texas"],
        "unresolved": [{"filter": "school"}],
        "suggestions": ["Add a company size"],
        "cost_micros": 12_000,
    }


def _assert_ai_query(q: SocialAIQuery) -> None:
    assert q.query == QUERY
    assert q.summary == "VP Sales in Austin"
    (change,) = q.changes
    assert change.filter == "title"
    assert change.action == "set"
    assert change.values[0].id == "t1"
    assert change.values[0].text == "VP Sales"
    assert change.values[0].exclude is False
    assert list(q.assumptions) == ["Austin means Texas"]
    assert q.unresolved == [{"filter": "school"}]
    assert list(q.suggestions) == ["Add a company size"]
    assert q.cost_micros == 12_000


def _import() -> dict[str, Any]:
    return {
        "id": IMP,
        "status": "running",
        "total": 50,
        "processed": 20,
        "created": 12,
        "updated": 3,
        "skipped": 1,
        "no_email": 4,
        "emails_found": 12,
        "contact_ids": [CID],
        "error": None,
        "created_at": TS,
        "updated_at": TS,
    }


def _assert_import(i: SocialImport) -> None:
    assert i.id == IMP
    assert i.status == "running"
    assert (i.total, i.processed, i.created, i.updated) == (50, 20, 12, 3)
    assert (i.skipped, i.no_email, i.emails_found) == (1, 4, 12)
    assert list(i.contact_ids) == [CID]
    assert i.error is None
    assert i.created_at == TS
    assert i.updated_at == TS


def _saved(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": SS,
        "name": "Austin VPs",
        "query": QUERY,
        "created_by": CID,
        "created_at": TS,
        "updated_at": TS,
    }
    data.update(overrides)
    return data


def _assert_saved(s: SocialSavedSearch) -> None:
    assert s.id == SS
    assert s.name == "Austin VPs"
    assert s.query == QUERY
    assert s.created_by == CID
    assert s.created_at == TS
    assert s.updated_at == TS


def _profile() -> dict[str, Any]:
    return {
        "person": _person(),
        "summary": "Sales leader",
        "current_title": "VP Sales",
        "current_company": "Initech",
        "industry": "Software",
        "follower_count": 1500,
        "relation": {
            "network_distance": "2nd",
            "invitation_pending": True,
            "is_following": False,
        },
        "experience": [
            {
                "title": "VP Sales",
                "company": "Initech",
                "started_on": "2023-01",
                "ended_on": None,
            }
        ],
    }


def _assert_profile(p: SocialProfile) -> None:
    assert p.person is not None
    assert p.person.full_name == "Jane Doe"
    assert p.summary == "Sales leader"
    assert p.current_title == "VP Sales"
    assert p.current_company == "Initech"
    assert p.industry == "Software"
    assert p.follower_count == 1500
    assert p.relation is not None
    assert p.relation.network_distance == "2nd"
    assert p.relation.invitation_pending is True
    assert p.relation.is_following is False
    (exp,) = p.experience
    assert (exp.title, exp.company, exp.started_on, exp.ended_on) == (
        "VP Sales",
        "Initech",
        "2023-01",
        None,
    )


def _conversation(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": CONV,
        "account_id": AID,
        "channel": "linkedin",
        "contact_id": CID,
        "participant": {
            "provider_id": "ACoAA",
            "public_id": "jane-doe",
            "full_name": "Jane Doe",
            "headline": "VP Sales",
            "profile_url": "https://www.linkedin.com/in/jane-doe",
            "picture_url": "https://cdn.test/j.jpg",
        },
        "kind": "direct",
        "unread_count": 2,
        "last_message_at": TS,
        "last_message_preview": "Sounds good",
        "created_at": TS,
        "updated_at": TS,
    }
    data.update(overrides)
    return data


def _assert_conversation(c: SocialConversation) -> None:
    assert c.id == CONV
    assert c.account_id == AID
    assert c.channel == "linkedin"
    assert c.contact_id == CID
    assert c.participant is not None
    assert c.participant.full_name == "Jane Doe"
    assert c.participant.public_id == "jane-doe"
    assert c.participant.profile_url == "https://www.linkedin.com/in/jane-doe"
    assert c.kind == "direct"
    assert c.unread_count == 2
    assert c.last_message_at == TS
    assert c.last_message_preview == "Sounds good"
    assert c.created_at == TS
    assert c.updated_at == TS


def _message(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": MSG,
        "conversation_id": CONV,
        "channel": "linkedin",
        "direction": "outbound",
        "body": "Thanks Jane",
        "sent_at": TS,
        "status": "sent",
        "kind": "text",
        "sent_by": CID,
        "created_at": TS,
    }
    data.update(overrides)
    return data


def _assert_message(m: SocialMessage) -> None:
    assert m.id == MSG
    assert m.conversation_id == CONV
    assert m.channel == "linkedin"
    assert m.direction == "outbound"
    assert m.body == "Thanks Jane"
    assert m.sent_at == TS
    assert m.status == "sent"
    assert m.kind == "text"
    assert m.sent_by == CID
    assert m.created_at == TS


def _activity() -> dict[str, Any]:
    return {
        "actions": [
            {
                "id": IMP,
                "account_id": AID,
                "campaign_id": CAMP,
                "campaign_name": "Q4",
                "contact_id": CID,
                "step_id": SS,
                "channel": "linkedin",
                "type": "invite",
                "status": "skipped",
                "skip_reason": "already_connected",
                "error_code": None,
                "queued_at": TS,
                "completed_at": TS,
                "created_at": TS,
                "updated_at": TS,
            }
        ],
        "conversations": [_conversation()],
    }


def _assert_activity(a: SocialContactActivity) -> None:
    (act,) = a.actions
    assert act.id == IMP
    assert act.account_id == AID
    assert act.campaign_id == CAMP
    assert act.campaign_name == "Q4"
    assert act.contact_id == CID
    assert act.step_id == SS
    assert act.channel == "linkedin"
    assert act.type == "invite"
    assert act.status == "skipped"
    assert act.skip_reason == "already_connected"
    assert act.error_code is None
    assert act.queued_at == TS
    assert act.completed_at == TS
    _assert_conversation(a.conversations[0])


def _page(items: list[dict[str, Any]], cursor: str | None = None) -> dict[str, Any]:
    return {
        "data": items,
        "pagination": {"next_cursor": cursor, "has_more": cursor is not None},
    }


# -- table of single-call methods ------------------------------------------------


INVITE_PAUSE = "3 of 40 invitations accepted, below the 10% threshold."
CAPACITY_CAMPAIGN = "8f1d6b2e-2b7a-4c9e-9a1f-0e6d4c3b2a10"


def _assert_invite_pause(account: Any) -> None:
    assert account.id == AID
    assert account.invite_pause == INVITE_PAUSE


def _capacity() -> dict[str, Any]:
    # graphkit.SocialCapacity: this payload is camelCase on the wire.
    return {
        "accountId": AID,
        "timezone": "Europe/Budapest",
        "asOf": "2026-12-26T09:00:00Z",
        "status": "active",
        "actions": [
            {
                "type": "invite",
                "dailyLimit": 20,
                "used": 4,
                "remaining": 16,
                "weeklyLimit": 100,
                "weeklyUsed": 31,
            }
        ],
        "campaigns": [
            {
                "campaignId": CAPACITY_CAMPAIGN,
                "name": "Q1",
                "priority": "high",
                "allocationMode": "weighted",
                "allocationWeight": 20,
                "reservedSlots": 2,
                "action": "invite",
                "used": 4,
                "expectedToday": 12,
                "previousExpectedToday": 9,
                "demand": 30,
                "nextAt": "2026-12-26T09:20:00Z",
                "reason": "",
            }
        ],
        "queue": [
            {
                "campaignId": "other",
                "name": "Other campaigns",
                "action": "message",
                "followUp": True,
                "at": "2026-12-26T09:20:00Z",
            }
        ],
    }


def _assert_capacity(cap: Any) -> None:
    assert cap.account_id == AID
    assert cap.as_of == "2026-12-26T09:00:00Z"
    assert (cap.timezone, cap.status) == ("Europe/Budapest", "active")
    action = cap.actions[0]
    assert (action.type, action.daily_limit, action.used) == ("invite", 20, 4)
    assert (action.remaining, action.weekly_limit, action.weekly_used) == (16, 100, 31)
    row = cap.campaigns[0]
    assert row.campaign_id == CAPACITY_CAMPAIGN
    assert (row.priority, row.allocation_mode) == ("high", "weighted")
    assert (row.allocation_weight, row.reserved_slots) == (20, 2)
    assert (row.expected_today, row.previous_expected_today) == (12, 9)
    assert (row.demand, row.next_at) == (30, "2026-12-26T09:20:00Z")
    queued = cap.queue[0]
    assert (queued.campaign_id, queued.follow_up) == ("other", True)
    assert queued.at == "2026-12-26T09:20:00Z"
    for model in (cap, action, row, queued):
        assert not model.model_extra


@dataclass
class Case:
    """One call: what the SDK sends and what it must make of the answer."""

    id: str
    call: Callable[[Any], Any]
    method: str
    path: str
    status: int = 200
    response: Any = None
    query: dict[str, str] = field(default_factory=dict)
    body: Any = None
    check: Callable[[Any], None] | None = None


def _check_none(result: Any) -> None:
    assert result is None


CASES: list[Case] = [
    Case(
        "status",
        lambda s: s.status(),
        "GET",
        "/social/status",
        response=_status(),
        check=_assert_status,
    ),
    Case(
        "channels",
        lambda s: s.channels(),
        "GET",
        "/social/channels",
        response=_channels(),
        check=_assert_channels,
    ),
    Case(
        "start_link",
        lambda s: s.start_link(),
        "POST",
        "/social/link",
        response={"url": "https://graphkit.test/link/ls_1", "expires_at": TS},
        check=lambda r: (
            (
                isinstance(r, SocialLinkStart)
                and r.url == "https://graphkit.test/link/ls_1"
                and r.expires_at == TS
            )
            or pytest.fail("link start not parsed")
        ),
    ),
    Case(
        "complete_link",
        lambda s: s.complete_link("ls_1"),
        "POST",
        "/social/link/ls_1/complete",
        response=_status(),
        check=_assert_status,
    ),
    Case(
        "unlink",
        lambda s: s.unlink(),
        "DELETE",
        "/social/link",
        status=204,
        check=_check_none,
    ),
    Case(
        "connect_quote",
        lambda s: s.connect_quote(account_id=AID),
        "GET",
        "/social/connect-quote",
        response=_quote(),
        query={"account_id": AID},
        check=_assert_quote,
    ),
    Case(
        "create_connection",
        lambda s: s.create_connection(
            acknowledged=True,
            channel="linkedin",
            timezone="Europe/London",
            accept=True,
        ),
        "POST",
        "/social/connections",
        status=201,
        response=_connect_result(),
        body={
            "channel": "linkedin",
            "timezone": "Europe/London",
            "accept": True,
            "acknowledged": True,
        },
        check=_assert_connect_result,
    ),
    Case(
        "create_connection_reconnect",
        lambda s: s.create_connection(acknowledged=True, account_id=AID),
        "POST",
        "/social/connections",
        status=201,
        response=_connect_result(),
        body={"account_id": AID, "acknowledged": True},
        check=_assert_connect_result,
    ),
    Case(
        "retrieve_connection",
        lambda s: s.retrieve_connection(SESSION),
        "GET",
        f"/social/connections/{SESSION}",
        response=_session(),
        check=_assert_session,
    ),
    Case(
        "sign_in",
        lambda s: s.sign_in(
            SESSION,
            method="password",
            username="ana@acme.test",
            password="hunter2",
            recruiter=False,
        ),
        "POST",
        f"/social/connections/{SESSION}/sign-in",
        response=_session(),
        body={
            "method": "password",
            "username": "ana@acme.test",
            "password": "hunter2",
            "recruiter": False,
        },
        check=_assert_session,
    ),
    Case(
        "sign_in_cookie",
        lambda s: s.sign_in(
            SESSION,
            method="cookie",
            cookies={"li_at": "AQE"},
            country="GB",
        ),
        "POST",
        f"/social/connections/{SESSION}/sign-in",
        response=_session(),
        body={"method": "cookie", "cookies": {"li_at": "AQE"}, "country": "GB"},
        check=_assert_session,
    ),
    Case(
        "sign_in_pairing_code",
        lambda s: s.sign_in(
            SESSION,
            method="pairing_code",
            phone_number="+447700900123",
            two_factor_password="pw",
        ),
        "POST",
        f"/social/connections/{SESSION}/sign-in",
        response=_session(),
        body={
            "method": "pairing_code",
            "phone_number": "+447700900123",
            "two_factor_password": "pw",
        },
        check=_assert_session,
    ),
    Case(
        "answer_checkpoint",
        lambda s: s.answer_checkpoint(SESSION, code="123456"),
        "POST",
        f"/social/connections/{SESSION}/answer",
        response=_session(),
        body={"code": "123456"},
        check=_assert_session,
    ),
    Case(
        "answer_checkpoint_choice",
        lambda s: s.answer_checkpoint(
            SESSION,
            choice="pin",
            choices=["a", "b"],
            two_factor_password="cloud",
            secret="1234",
        ),
        "POST",
        f"/social/connections/{SESSION}/answer",
        response=_session(),
        body={
            "choice": "pin",
            "choices": ["a", "b"],
            "two_factor_password": "cloud",
            "secret": "1234",
        },
        check=_assert_session,
    ),
    Case(
        "choose_method",
        lambda s: s.choose_method(SESSION, challenge="sms"),
        "POST",
        f"/social/connections/{SESSION}/method",
        response=_session(),
        body={"challenge": "sms"},
        check=_assert_session,
    ),
    Case(
        "resend_code",
        lambda s: s.resend_code(SESSION),
        "POST",
        f"/social/connections/{SESSION}/resend",
        response=_session(),
        check=_assert_session,
    ),
    Case(
        "cancel_connection",
        lambda s: s.cancel_connection(SESSION),
        "DELETE",
        f"/social/connections/{SESSION}",
        status=204,
        check=_check_none,
    ),
    Case(
        "retrieve_account",
        lambda s: s.retrieve_account(AID),
        "GET",
        f"/social/accounts/{AID}",
        response=_account(),
        check=_assert_account,
    ),
    Case(
        "update_account",
        lambda s: s.update_account(
            AID,
            limits={"invite": 25},
            weekly_limits={"invite": 120},
            working_hours={"days": [1, 2], "start": "08:00", "end": "16:00"},
            timezone="Europe/Paris",
            warmup={"enabled": True, "weeks": 3, "start_percent": 20},
            withdraw_invites_after_days=14,
        ),
        "PATCH",
        f"/social/accounts/{AID}",
        response=_account(),
        body={
            "limits": {"invite": 25},
            "weekly_limits": {"invite": 120},
            "working_hours": {"days": [1, 2], "start": "08:00", "end": "16:00"},
            "timezone": "Europe/Paris",
            "warmup": {"enabled": True, "weeks": 3, "start_percent": 20},
            "withdraw_invites_after_days": 14,
        },
        check=_assert_account,
    ),
    Case(
        "pause_account",
        lambda s: s.pause_account(AID),
        "POST",
        f"/social/accounts/{AID}/pause",
        response=_account(),
        check=_assert_account,
    ),
    Case(
        "resume_account",
        lambda s: s.resume_account(AID),
        "POST",
        f"/social/accounts/{AID}/resume",
        response=_account(),
        check=_assert_account,
    ),
    Case(
        "resume_invites",
        lambda s: s.resume_invites(AID),
        "POST",
        f"/social/accounts/{AID}/resume-invites",
        response=_account() | {"invite_pause": INVITE_PAUSE},
        check=_assert_invite_pause,
    ),
    Case(
        "account_capacity",
        lambda s: s.account_capacity(AID),
        "GET",
        f"/social/accounts/{AID}/capacity",
        response=_capacity(),
        check=_assert_capacity,
    ),
    Case(
        "account_capacity_preview",
        lambda s: s.account_capacity(AID, campaign_id=CAPACITY_CAMPAIGN),
        "GET",
        f"/social/accounts/{AID}/capacity",
        query={"campaign_id": CAPACITY_CAMPAIGN},
        response=_capacity(),
        check=_assert_capacity,
    ),
    Case(
        "resync_account",
        lambda s: s.resync_account(AID),
        "POST",
        f"/social/accounts/{AID}/resync",
        response=_account(),
        check=_assert_account,
    ),
    Case(
        "remove_account",
        lambda s: s.remove_account(AID),
        "DELETE",
        f"/social/accounts/{AID}",
        status=204,
        check=_check_none,
    ),
    Case(
        "delete_audio",
        lambda s: s.delete_audio(AUDIO),
        "DELETE",
        f"/social/audio/{AUDIO}",
        status=204,
        check=_check_none,
    ),
    Case(
        "search_catalog",
        lambda s: s.search_catalog(),
        "GET",
        "/social/search/catalog",
        response={"data": [{"id": "people", "cap": 2500, "groups": []}]},
        check=lambda r: (
            (isinstance(r, SocialSearchCatalog) and r.data[0]["cap"] == 2500)
            or pytest.fail("catalog not parsed")
        ),
    ),
    Case(
        "search",
        lambda s: s.search(query=QUERY, account_id=AID, cursor="sc1", limit=25),
        "POST",
        "/social/search",
        response=_search_page(),
        body={"account_id": AID, "query": QUERY, "cursor": "sc1", "limit": 25},
        check=_assert_search_page,
    ),
    Case(
        "typeahead",
        lambda s: s.typeahead(source="people", filter="title", q="vp", account_id=AID),
        "GET",
        "/social/search/typeahead",
        response={"data": [{"id": "t1", "name": "VP Sales", "label": "Title"}]},
        query={"source": "people", "filter": "title", "q": "vp", "account_id": AID},
        check=lambda r: (
            (
                isinstance(r, SocialTypeahead)
                and (r.data[0].id, r.data[0].name, r.data[0].label)
                == ("t1", "VP Sales", "Title")
            )
            or pytest.fail("typeahead not parsed")
        ),
    ),
    Case(
        "parse_url",
        lambda s: s.parse_url(url="https://www.linkedin.com/search/results/people/"),
        "POST",
        "/social/search/parse-url",
        response={"query": QUERY},
        body={"url": "https://www.linkedin.com/search/results/people/"},
        check=lambda r: (
            (isinstance(r, SocialQuery) and r.query == QUERY)
            or pytest.fail("parsed query missing")
        ),
    ),
    Case(
        "build_query",
        lambda s: s.build_query(
            prompt="VPs of sales in Austin", source="people", current_query=QUERY
        ),
        "POST",
        "/social/search/ai",
        response=_ai_query(),
        body={
            "prompt": "VPs of sales in Austin",
            "source": "people",
            "current_query": QUERY,
        },
        check=_assert_ai_query,
    ),
    Case(
        "import_leads",
        lambda s: s.import_leads(
            query=QUERY,
            keys=["hit_1"],
            account_id=AID,
            segment_ids=[SS],
            category_ids=["cat"],
            campaign_ids=[CAMP],
            skip_existing=True,
        ),
        "POST",
        "/social/search/import",
        response={
            "created": 0,
            "updated": 1,
            "skipped": 0,
            "no_email": 2,
            "contact_ids": [CID],
        },
        body={
            "query": QUERY,
            "keys": ["hit_1"],
            "account_id": AID,
            "segment_ids": [SS],
            "category_ids": ["cat"],
            "campaign_ids": [CAMP],
            "skip_existing": True,
        },
        check=lambda r: (
            (
                isinstance(r, SocialImportResult)
                and (r.created, r.updated, r.skipped, r.no_email) == (0, 1, 0, 2)
                and list(r.contact_ids) == [CID]
                and r.import_id is None
            )
            or pytest.fail("import result not parsed")
        ),
    ),
    Case(
        "import_leads_find_emails",
        lambda s: s.import_leads(query=QUERY, max=50, find_emails=True),
        "POST",
        "/social/search/import",
        status=202,
        response={"import_id": IMP},
        body={"query": QUERY, "max": 50, "find_emails": True},
        check=lambda r: (
            (isinstance(r, SocialImportResult) and r.import_id == IMP)
            or pytest.fail("import id missing")
        ),
    ),
    Case(
        "retrieve_import",
        lambda s: s.retrieve_import(IMP),
        "GET",
        f"/social/imports/{IMP}",
        response=_import(),
        check=_assert_import,
    ),
    Case(
        "contact_activity",
        lambda s: s.contact_activity(CID),
        "GET",
        f"/social/contacts/{CID}/activity",
        response=_activity(),
        check=_assert_activity,
    ),
    Case(
        "retrieve_profile",
        lambda s: s.retrieve_profile(recipient="jane-doe", account_id=AID),
        "GET",
        "/social/profiles",
        response=_profile(),
        query={"recipient": "jane-doe", "account_id": AID},
        check=_assert_profile,
    ),
    Case(
        "create_saved_search",
        lambda s: s.create_saved_search(name="Austin VPs", query=QUERY),
        "POST",
        "/social/saved-searches",
        status=201,
        response=_saved(),
        body={"name": "Austin VPs", "query": QUERY},
        check=_assert_saved,
    ),
    Case(
        "update_saved_search",
        lambda s: s.update_saved_search(SS, name="Austin VPs"),
        "PATCH",
        f"/social/saved-searches/{SS}",
        response=_saved(),
        body={"name": "Austin VPs"},
        check=_assert_saved,
    ),
    Case(
        "delete_saved_search",
        lambda s: s.delete_saved_search(SS),
        "DELETE",
        f"/social/saved-searches/{SS}",
        status=204,
        check=_check_none,
    ),
    Case(
        "retrieve_conversation",
        lambda s: s.retrieve_conversation(CONV),
        "GET",
        f"/social/conversations/{CONV}",
        response=_conversation(),
        check=_assert_conversation,
    ),
    Case(
        "send_message",
        lambda s: s.send_message(CONV, body="Thanks Jane"),
        "POST",
        f"/social/conversations/{CONV}/messages",
        status=201,
        response=_message(),
        body={"body": "Thanks Jane"},
        check=_assert_message,
    ),
    Case(
        "send_voice_message",
        lambda s: s.send_message(CONV, voice={"mode": "recording", "audio_id": AUDIO}),
        "POST",
        f"/social/conversations/{CONV}/messages",
        status=201,
        response=_message(),
        body={"voice": {"mode": "recording", "audio_id": AUDIO}},
        check=_assert_message,
    ),
    Case(
        "mark_read",
        lambda s: s.mark_read(CONV),
        "POST",
        f"/social/conversations/{CONV}/read",
        status=204,
        check=_check_none,
    ),
]


def _mock(case: Case) -> respx.Route:
    response = (
        httpx.Response(case.status)
        if case.response is None
        else httpx.Response(case.status, json=case.response)
    )
    return respx.route(method=case.method, url=f"{BASE_URL}{case.path}").mock(
        return_value=response
    )


def _assert_request(case: Case, route: respx.Route) -> None:
    assert route.call_count == 1
    req = route.calls.last.request
    assert req.method == case.method
    assert req.url.path == f"/v1{case.path}"
    assert dict(req.url.params) == case.query
    if case.body is None:
        assert req.content in (b"", b"{}", b"null")
    else:
        assert json.loads(req.content) == case.body
    if case.method == "POST":
        assert req.headers.get("Idempotency-Key")


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
@respx.mock
def test_social_call(client: Warmbly, case: Case) -> None:
    route = _mock(case)
    result = case.call(client.social)
    _assert_request(case, route)
    assert case.check is not None
    case.check(result)


@pytest.mark.anyio
@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
@respx.mock
async def test_social_call_async(aclient: AsyncWarmbly, case: Case) -> None:
    route = _mock(case)
    result = await case.call(aclient.social)
    _assert_request(case, route)
    assert case.check is not None
    case.check(result)


def test_every_social_method_is_covered() -> None:
    from warmbly.resources.social import AsyncSocial, Social

    public = {n for n in vars(Social) if not n.startswith("_")}
    assert public == {n for n in vars(AsyncSocial) if not n.startswith("_")}
    listed = {
        "list_accounts",
        "list_saved_searches",
        "list_conversations",
        "list_messages",
        "upload_audio",
    }
    missing = {m for m in public - listed if not any(c.id.startswith(m) for c in CASES)}
    assert not missing


# -- list routes -------------------------------------------------------------------


LISTS = [
    (
        "list_accounts",
        lambda s: s.list_accounts(limit=1),
        "/social/accounts",
        _account,
        _assert_account,
        {"limit": "1"},
    ),
    (
        "list_saved_searches",
        lambda s: s.list_saved_searches(limit=1),
        "/social/saved-searches",
        _saved,
        _assert_saved,
        {"limit": "1"},
    ),
    (
        "list_conversations",
        lambda s: s.list_conversations(
            account_id=AID, channel="linkedin", contact_id=CID, unread=True, limit=1
        ),
        "/social/conversations",
        _conversation,
        _assert_conversation,
        {
            "account_id": AID,
            "channel": "linkedin",
            "contact_id": CID,
            "unread": "true",
            "limit": "1",
        },
    ),
    (
        "list_messages",
        lambda s: s.list_messages(CONV, limit=1),
        f"/social/conversations/{CONV}/messages",
        _message,
        _assert_message,
        {"limit": "1"},
    ),
]


def _mock_list(path: str, make: Callable[..., dict[str, Any]]) -> respx.Route:
    return respx.get(f"{BASE_URL}{path}").mock(
        side_effect=[
            httpx.Response(200, json=_page([make()], "c2")),
            httpx.Response(200, json=_page([make(id="second")])),
        ]
    )


@pytest.mark.parametrize("entry", LISTS, ids=[e[0] for e in LISTS])
@respx.mock
def test_social_list_paginates(client: Warmbly, entry: Any) -> None:
    _, call, path, make, check, query = entry
    route = _mock_list(path, make)
    items = list(call(client.social))
    assert [i.id for i in items][1] == "second"
    check(items[0])
    assert dict(route.calls[0].request.url.params) == query
    assert route.calls[1].request.url.params["cursor"] == "c2"


@pytest.mark.anyio
@pytest.mark.parametrize("entry", LISTS, ids=[e[0] for e in LISTS])
@respx.mock
async def test_social_list_paginates_async(aclient: AsyncWarmbly, entry: Any) -> None:
    _, call, path, make, check, query = entry
    route = _mock_list(path, make)
    items = [i async for i in call(aclient.social)]
    assert [i.id for i in items][1] == "second"
    check(items[0])
    assert dict(route.calls[0].request.url.params) == query
    assert route.calls[1].request.url.params["cursor"] == "c2"


# -- voice note upload ------------------------------------------------------------


@respx.mock
def test_upload_audio(client: Warmbly) -> None:
    route = respx.post(f"{BASE_URL}/social/audio").mock(
        return_value=httpx.Response(201, json=_AUDIO)
    )
    _assert_audio(client.social.upload_audio(file=b"\x00m4a", duration_seconds=42))
    req = route.calls.last.request
    assert req.headers["content-type"].startswith("multipart/form-data")
    assert b'name="file"; filename="voice-note.m4a"' in req.content
    assert b'name="duration_seconds"' in req.content
    assert b"42" in req.content
    assert b"\x00m4a" in req.content


@pytest.mark.anyio
@respx.mock
async def test_upload_audio_async(aclient: AsyncWarmbly) -> None:
    route = respx.post(f"{BASE_URL}/social/audio").mock(
        return_value=httpx.Response(201, json=_AUDIO)
    )
    _assert_audio(
        await aclient.social.upload_audio(
            file=b"ogg",
            duration_seconds=7,
            filename="note.ogg",
            content_type="audio/ogg",
        )
    )
    req = route.calls.last.request
    assert b'filename="note.ogg"' in req.content
    assert b"audio/ogg" in req.content


# -- forward compatibility ------------------------------------------------------------


def test_unknown_fields_and_values_never_raise() -> None:
    a = SocialAccount.model_validate(
        _account(status="brand_new_state", channel="mastodon", future_field=1)
    )
    assert a.status == "brand_new_state"
    assert a.channel == "mastodon"


# -- campaign social senders ---------------------------------------------------------


@respx.mock
def test_campaign_social_accounts(client: Warmbly) -> None:
    respx.get(f"{BASE_URL}/campaigns/{CAMP}/social-accounts").mock(
        return_value=httpx.Response(200, json={"account_ids": [AID]})
    )
    got = client.campaigns.social_accounts(CAMP)
    assert isinstance(got, CampaignSocialAccounts)
    assert list(got.account_ids) == [AID]


@respx.mock
def test_set_campaign_social_accounts(client: Warmbly) -> None:
    route = respx.put(f"{BASE_URL}/campaigns/{CAMP}/social-accounts").mock(
        return_value=httpx.Response(200, json={"account_ids": [AID]})
    )
    got = client.campaigns.set_social_accounts(CAMP, account_ids=(AID,))
    assert list(got.account_ids) == [AID]
    assert json.loads(route.calls.last.request.content) == {"account_ids": [AID]}


@respx.mock
def test_set_campaign_social_accounts_empty(client: Warmbly) -> None:
    route = respx.put(f"{BASE_URL}/campaigns/{CAMP}/social-accounts").mock(
        return_value=httpx.Response(200, json={"account_ids": []})
    )
    got = client.campaigns.set_social_accounts(CAMP, account_ids=[])
    assert list(got.account_ids) == []
    assert json.loads(route.calls.last.request.content) == {"account_ids": []}


@pytest.mark.anyio
@respx.mock
async def test_campaign_social_accounts_async(aclient: AsyncWarmbly) -> None:
    respx.get(f"{BASE_URL}/campaigns/{CAMP}/social-accounts").mock(
        return_value=httpx.Response(200, json={"account_ids": [AID]})
    )
    got = await aclient.campaigns.social_accounts(CAMP)
    assert list(got.account_ids) == [AID]


@pytest.mark.anyio
@respx.mock
async def test_set_campaign_social_accounts_async(aclient: AsyncWarmbly) -> None:
    route = respx.put(f"{BASE_URL}/campaigns/{CAMP}/social-accounts").mock(
        return_value=httpx.Response(200, json={"account_ids": [AID]})
    )
    got = await aclient.campaigns.set_social_accounts(CAMP, account_ids=[AID])
    assert list(got.account_ids) == [AID]
    assert json.loads(route.calls.last.request.content) == {"account_ids": [AID]}


@respx.mock
def test_campaign_retrieve_reads_social_fields(client: Warmbly) -> None:
    respx.get(f"{BASE_URL}/campaigns/{CAMP}").mock(
        return_value=httpx.Response(
            200,
            json={
                "id": CAMP,
                "name": "Q4",
                "social_account_ids": [AID],
                "social_missing_handle_count": 7,
            },
        )
    )
    c = client.campaigns.retrieve(CAMP)
    assert isinstance(c, Campaign)
    assert list(c.social_account_ids or []) == [AID]
    assert c.social_missing_handle_count == 7


def test_campaign_list_row_has_no_social_fields() -> None:
    c = Campaign.model_validate({"id": CAMP})
    assert c.social_account_ids is None
    assert c.social_missing_handle_count is None


# -- contacts ---------------------------------------------------------------------------


def test_contact_reads_social_identities() -> None:
    c = Contact.model_validate(
        {
            "id": CID,
            "email": "jane@initech.test",
            "social": {
                "linkedin": {"handle": "jane-doe", "consent_basis": None},
                "whatsapp": {
                    "handle": "+447700900123",
                    "consent_basis": "opt_in",
                    "consent_recorded_at": TS,
                },
            },
        }
    )
    assert c.social["linkedin"].handle == "jane-doe"
    assert c.social["linkedin"].consent_basis is None
    assert c.social["whatsapp"].consent_basis == "opt_in"
    assert c.social["whatsapp"].consent_recorded_at == TS
    assert Contact.model_validate({"id": CID}).social == {}


@respx.mock
def test_contact_update_sends_social(client: Warmbly) -> None:
    route = respx.patch(f"{BASE_URL}/contacts/{CID}").mock(
        return_value=httpx.Response(
            200,
            json={"id": CID, "social": {"linkedin": {"handle": "jane-doe"}}},
        )
    )
    c = client.contacts.update(
        CID,
        social={"linkedin": {"handle": "jane-doe"}, "whatsapp": None},
    )
    assert c.social["linkedin"].handle == "jane-doe"
    assert json.loads(route.calls.last.request.content) == {
        "social": {"linkedin": {"handle": "jane-doe"}, "whatsapp": None}
    }


@pytest.mark.anyio
@respx.mock
async def test_contact_update_sends_social_async(aclient: AsyncWarmbly) -> None:
    route = respx.patch(f"{BASE_URL}/contacts/{CID}").mock(
        return_value=httpx.Response(200, json={"id": CID})
    )
    await aclient.contacts.update(
        CID, social={"facebook": {"handle": "100004", "consent_basis": "friend"}}
    )
    assert json.loads(route.calls.last.request.content) == {
        "social": {"facebook": {"handle": "100004", "consent_basis": "friend"}}
    }


# -- other shapes that moved --------------------------------------------------------------


def test_unibox_overview_social_unread() -> None:
    o = UniboxOverview.model_validate({"total": 4, "social_unread": 3})
    assert o.social_unread == 3
    assert UniboxOverview.model_validate({"total": 4}).social_unread is None


@respx.mock
def test_campaign_analytics_social(client: Warmbly) -> None:
    respx.get(url__regex=rf"{BASE_URL}/analytics/campaigns?/{CAMP}.*").mock(
        return_value=httpx.Response(
            200,
            json={
                "social": {
                    "invites_sent": 10,
                    "invites_accepted": 4,
                    "acceptance_rate": 0.4,
                    "messages_sent": 6,
                    "inmails_sent": 1,
                    "voice_notes_sent": 2,
                    "replies": 3,
                    "by_channel": {"linkedin": {"actions_sent": 19, "replies": 3}},
                }
            },
        )
    )
    r = client.analytics.campaign(CAMP)
    assert r.social is not None
    assert r.social.invites_sent == 10
    assert r.social.invites_accepted == 4
    assert r.social.acceptance_rate == 0.4
    assert r.social.messages_sent == 6
    assert r.social.inmails_sent == 1
    assert r.social.voice_notes_sent == 2
    assert r.social.replies == 3
    assert r.social.by_channel["linkedin"].actions_sent == 19
    assert r.social.by_channel["linkedin"].replies == 3


def test_store_status_pauses_and_social_seats() -> None:
    s = StoreStatus.model_validate(
        {
            "enabled": True,
            "sales_paused": True,
            "mailbox_orders_paused": True,
            "next_bundle": {
                "charge_on": TS,
                "mailboxes": 3,
                "social_seats": 2,
                "amount_micros": 108_500_000,
            },
        }
    )
    assert s.sales_paused is True
    assert s.mailbox_orders_paused is True
    assert s.next_bundle is not None
    assert s.next_bundle.social_seats == 2
    assert s.next_bundle.mailboxes == 3


# -- events, errors ---------------------------------------------------------------------------


def test_social_gateway_events_and_permissions() -> None:
    assert EVENT_PERMISSIONS[GatewayEvent.SOCIAL_ACCOUNT_UPDATED] == "manage_emails"
    assert EVENT_PERMISSIONS[GatewayEvent.SOCIAL_CONNECTION_UPDATED] == "manage_emails"
    assert EVENT_PERMISSIONS[GatewayEvent.SOCIAL_LINK_UPDATED] == "manage_emails"
    assert EVENT_PERMISSIONS[GatewayEvent.SOCIAL_MESSAGE] == "access_unibox"
    assert EVENT_PERMISSIONS[GatewayEvent.SOCIAL_IMPORT_UPDATED] == "view_contacts"
    assert EVENT_PERMISSIONS[GatewayEvent.SOCIAL_ACTION_UPDATED] == "view_campaigns"


def test_social_error_codes() -> None:
    assert ErrorCode.SOCIAL_UNAVAILABLE == "social_unavailable"
    assert ErrorCode.SOCIAL_ACCEPT_REQUIRED == "social_accept_required"
    assert ErrorCode.SOCIAL_ACCOUNTS_REQUIRED == "social_accounts_required"
    assert ErrorCode.INVALID_SOCIAL_HANDLE == "invalid_social_handle"
    assert ErrorCode.CONSENT_REQUIRED == "consent_required"
    assert ErrorCode.STORE_SALES_PAUSED == "store_sales_paused"
    assert ErrorCode.MAILBOX_ORDERS_PAUSED == "mailbox_orders_paused"


def test_sign_in_secrets_stay_out_of_logs_and_repr() -> None:
    from warmbly._utils._logs import redact
    from warmbly.resources.social import SocialCheckpoint

    scrubbed = redact(
        {
            "method": "cookie",
            "cookies": {"li_at": "AQE"},
            "two_factor_password": "cloud",
            "password": "hunter2",
            "code": "123456",
        }
    )
    assert scrubbed == {
        "method": "cookie",
        "cookies": "[redacted]",
        "two_factor_password": "[redacted]",
        "password": "[redacted]",
        "code": "[redacted]",
    }
    cp = SocialCheckpoint.model_validate(
        {"type": "pairing_code", "pairing_code": "ABCD-1234", "qr_code": "2@x"}
    )
    assert cp.pairing_code == "ABCD-1234"
    assert "ABCD-1234" not in repr(cp)
    assert "2@x" not in repr(cp)


@pytest.mark.parametrize(
    "call",
    [
        lambda s: s.sign_in(SESSION, method="qr"),
        lambda s: s.answer_checkpoint(SESSION, code="1"),
    ],
    ids=["sign_in", "answer_checkpoint"],
)
@respx.mock
def test_sign_in_is_never_resent(call: Callable[[Any], Any]) -> None:
    from warmbly._exceptions import InternalServerError

    route = respx.post(url__regex=rf"{BASE_URL}/social/connections/.*").mock(
        return_value=httpx.Response(503, json={"code": "social_unavailable"})
    )
    c = Warmbly(api_key="wmbly_test", base_url=BASE_URL, max_retries=2)
    try:
        with pytest.raises(InternalServerError):
            call(c.social)
        assert route.call_count == 1
    finally:
        c.close()


@pytest.mark.anyio
@respx.mock
async def test_sign_in_is_never_resent_async() -> None:
    from warmbly._exceptions import InternalServerError

    route = respx.post(f"{BASE_URL}/social/connections/{SESSION}/answer").mock(
        return_value=httpx.Response(502)
    )
    async with AsyncWarmbly(
        api_key="wmbly_test", base_url=BASE_URL, max_retries=2
    ) as c:
        with pytest.raises(InternalServerError):
            await c.social.answer_checkpoint(SESSION, code="1")
    assert route.call_count == 1


@respx.mock
def test_sign_in_retries_when_the_caller_opts_in() -> None:
    route = respx.post(f"{BASE_URL}/social/connections/{SESSION}/sign-in").mock(
        side_effect=[httpx.Response(502), httpx.Response(200, json=_session())]
    )
    c = Warmbly(api_key="wmbly_test", base_url=BASE_URL, max_retries=0)
    try:
        c._retry_delay = lambda attempt, headers: 0  # type: ignore[method-assign]
        s = c.social.sign_in(SESSION, method="qr", options={"max_retries": 1})
        _assert_session(s)
        assert route.call_count == 2
    finally:
        c.close()
