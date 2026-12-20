"""Tests for the ``members`` resource (``/organization`` routes), sync and async."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterator

import httpx
import pytest
import respx

from warmbly import AsyncWarmbly, Warmbly
from warmbly.resources.members import MemberAccess

BASE_URL = "https://api.warmbly.com/v1"

USER_ID = "4f9c2a10-6d3b-4e8a-9b71-2c5d8e0f1a23"
ROLE_ID = "9a1b2c3d-4e5f-4a6b-8c7d-0e1f2a3b4c5d"
INVITE_ID = "7c6d5e4f-3a2b-4c1d-9e8f-7a6b5c4d3e2f"

MEMBER = {
    "id": "0b8e6d4c-2a19-4f37-8e5d-3c1b9a7f5e2d",
    "organization_id": "1d2e3f40-5a6b-4c7d-8e9f-a0b1c2d3e4f5",
    "user_id": USER_ID,
    "role": "member",
    "role_id": ROLE_ID,
    "roles": [{"id": ROLE_ID, "name": "SDR", "color": "#4f46e5"}],
    "permissions": 1543,
    "invited_by": "aa11bb22-cc33-4d44-8e55-ff6677889900",
    "invited_at": "2026-11-02T09:15:00Z",
    "accepted_at": "2026-11-02T10:01:12Z",
    "access_scope": "restricted",
    "access": {
        "scope": "restricted",
        "campaign_folder_ids": ["f0f0f0f0-0000-4000-8000-000000000001"],
        "campaign_ids": [],
        "email_account_ids": ["e0e0e0e0-0000-4000-8000-000000000002"],
    },
    "scope_actions": 3,
    "user": {
        "id": USER_ID,
        "first_name": "Ada",
        "last_name": "Byron",
        "email": "ada@example.com",
        "avatar_url": None,
    },
    "agency": {"id": "ag-1", "name": "Northwind Agency", "can_leave": True},
    "email": "ada@example.com",
    "name": "Ada Byron",
}

INVITATION = {
    "id": INVITE_ID,
    "organization_id": "1d2e3f40-5a6b-4c7d-8e9f-a0b1c2d3e4f5",
    "email": "new@example.com",
    "role": "member",
    "roles": [{"id": ROLE_ID, "name": "SDR", "color": "#4f46e5"}],
    "permissions": 1543,
    "invited_by": USER_ID,
    "expires_at": "2026-12-27T09:00:00Z",
    "created_at": "2026-12-20T09:00:00Z",
    "access": {
        "scope": "workspace",
        "campaign_folder_ids": [],
        "campaign_ids": [],
        "email_account_ids": [],
    },
    "expired": True,
    "invited_by_user": {"id": USER_ID, "first_name": "Ada", "last_name": "Byron"},
}

ROLE = {
    "id": ROLE_ID,
    "organization_id": "1d2e3f40-5a6b-4c7d-8e9f-a0b1c2d3e4f5",
    "name": "SDR",
    "description": "Sends and replies",
    "color": "#4f46e5",
    "permissions": 1543,
    "acts_in_scope": True,
    "member_count": 4,
    "created_at": "2026-10-01T00:00:00Z",
    "updated_at": "2026-11-01T00:00:00Z",
}

SENDER = {
    "id": "e0e0e0e0-0000-4000-8000-000000000002",
    "email": "ada@send.example.com",
    "name": "Ada",
    "campaign_ids": ["c1c1c1c1-0000-4000-8000-000000000003"],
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


def _body(route: respx.Route) -> dict:
    return json.loads(route.calls.last.request.content)


def _mock_all() -> dict[str, respx.Route]:
    return {
        "list": respx.get(f"{BASE_URL}/organization/members").mock(
            return_value=httpx.Response(200, json={"data": [MEMBER]})
        ),
        "invite": respx.post(f"{BASE_URL}/organization/members/invite").mock(
            return_value=httpx.Response(
                201, json={"message": "invitation sent", "invitation": INVITATION}
            )
        ),
        "update": respx.patch(f"{BASE_URL}/organization/members/{USER_ID}").mock(
            return_value=httpx.Response(200, json=MEMBER)
        ),
        "remove": respx.delete(f"{BASE_URL}/organization/members/{USER_ID}").mock(
            return_value=httpx.Response(200, json={"message": "member removed"})
        ),
        "access": respx.get(f"{BASE_URL}/organization/members/{USER_ID}/access").mock(
            return_value=httpx.Response(200, json=MEMBER["access"])
        ),
        "set_access": respx.put(
            f"{BASE_URL}/organization/members/{USER_ID}/access"
        ).mock(return_value=httpx.Response(200, json=MEMBER)),
        "senders": respx.get(f"{BASE_URL}/organization/access/suggested-senders").mock(
            return_value=httpx.Response(200, json={"data": [SENDER]})
        ),
        "roles": respx.get(f"{BASE_URL}/organization/roles").mock(
            return_value=httpx.Response(200, json={"data": [ROLE]})
        ),
        "create_role": respx.post(f"{BASE_URL}/organization/roles").mock(
            return_value=httpx.Response(201, json=ROLE)
        ),
        "update_role": respx.patch(f"{BASE_URL}/organization/roles/{ROLE_ID}").mock(
            return_value=httpx.Response(200, json=ROLE)
        ),
        "delete_role": respx.delete(f"{BASE_URL}/organization/roles/{ROLE_ID}").mock(
            return_value=httpx.Response(204)
        ),
        "invitations": respx.get(f"{BASE_URL}/organization/invitations").mock(
            return_value=httpx.Response(200, json={"data": [INVITATION]})
        ),
        "cancel": respx.delete(f"{BASE_URL}/organization/invitations/{INVITE_ID}").mock(
            return_value=httpx.Response(200, json={"message": "invitation cancelled"})
        ),
        "link": respx.get(f"{BASE_URL}/organization/invitations/{INVITE_ID}/link").mock(
            return_value=httpx.Response(200, json={"token": "inv_tok_abc"})
        ),
    }


def _assert_member(member) -> None:
    assert member.user_id == USER_ID
    assert member.roles[0].name == "SDR"
    assert member.permissions == 1543
    assert member.access_scope == "restricted"
    assert member.access is not None
    assert member.access.campaign_folder_ids == ["f0f0f0f0-0000-4000-8000-000000000001"]
    assert member.scope_actions == 3
    assert member.user is not None and member.user.first_name == "Ada"
    assert member.agency is not None and member.agency.name == "Northwind Agency"
    assert member.email == "ada@example.com"
    assert member.accepted_at == "2026-11-02T10:01:12Z"


@respx.mock
def test_members_sync(client: Warmbly) -> None:
    routes = _mock_all()

    members = list(client.members.list())
    _assert_member(members[0])

    sent = client.members.invite(
        email="new@example.com",
        role_ids=[ROLE_ID],
        access=MemberAccess(scope="restricted", campaign_ids=["c1"]),
    )
    assert _body(routes["invite"]) == {
        "email": "new@example.com",
        "role_ids": [ROLE_ID],
        "access": {
            "scope": "restricted",
            "campaign_folder_ids": [],
            "campaign_ids": ["c1"],
            "email_account_ids": [],
        },
    }
    assert routes["invite"].calls.last.request.headers.get("Idempotency-Key")
    assert sent.message == "invitation sent"
    assert sent.invitation is not None
    assert sent.invitation.expired is True
    assert sent.invitation.invited_by_user is not None
    assert sent.invitation.invited_by_user.last_name == "Byron"
    assert sent.invitation.access is not None
    assert sent.invitation.access.scope == "workspace"

    client.members.invite(email="plain@example.com")
    assert _body(routes["invite"]) == {"email": "plain@example.com"}

    _assert_member(client.members.update(USER_ID, role_ids=[ROLE_ID]))
    assert _body(routes["update"]) == {"role_ids": [ROLE_ID]}

    assert client.members.remove(USER_ID).message == "member removed"

    access = client.members.access(USER_ID)
    assert access.scope == "restricted"
    assert access.email_account_ids == ["e0e0e0e0-0000-4000-8000-000000000002"]

    _assert_member(
        client.members.set_access(
            USER_ID,
            scope="restricted",
            campaign_folder_ids=["f1"],
            campaign_ids=["c1"],
            email_account_ids=["e1"],
        )
    )
    assert _body(routes["set_access"]) == {
        "scope": "restricted",
        "campaign_folder_ids": ["f1"],
        "campaign_ids": ["c1"],
        "email_account_ids": ["e1"],
    }
    client.members.set_access(USER_ID, scope="workspace")
    assert _body(routes["set_access"]) == {"scope": "workspace"}

    senders = list(
        client.members.suggested_senders(
            campaign_ids=["c1", "c2"], campaign_folder_ids=["f1"]
        )
    )
    params = routes["senders"].calls.last.request.url.params
    assert params["campaign_ids"] == "c1,c2"
    assert params["campaign_folder_ids"] == "f1"
    assert senders[0].email == "ada@send.example.com"
    assert senders[0].campaign_ids == ["c1c1c1c1-0000-4000-8000-000000000003"]
    list(client.members.suggested_senders())
    assert not routes["senders"].calls.last.request.url.params

    roles = list(client.members.list_roles())
    assert roles[0].acts_in_scope is True
    assert roles[0].member_count == 4

    role = client.members.create_role(
        name="SDR",
        permissions=1543,
        description="Sends and replies",
        color="#4f46e5",
        acts_in_scope=True,
    )
    assert _body(routes["create_role"]) == {
        "name": "SDR",
        "description": "Sends and replies",
        "color": "#4f46e5",
        "permissions": 1543,
        "acts_in_scope": True,
    }
    assert role.description == "Sends and replies"

    client.members.update_role(ROLE_ID, permissions=3)
    assert _body(routes["update_role"]) == {"permissions": 3}

    assert client.members.delete_role(ROLE_ID) is None

    invites = list(client.members.list_invitations(include_expired=True))
    assert routes["invitations"].calls.last.request.url.params["include_expired"] == (
        "true"
    )
    assert invites[0].email == "new@example.com"
    assert invites[0].roles[0].id == ROLE_ID

    assert client.members.cancel_invitation(INVITE_ID).message == (
        "invitation cancelled"
    )
    assert client.members.invitation_link(INVITE_ID).token == "inv_tok_abc"


@pytest.mark.anyio
@respx.mock
async def test_members_async(aclient: AsyncWarmbly) -> None:
    routes = _mock_all()

    members = [m async for m in aclient.members.list()]
    _assert_member(members[0])

    sent = await aclient.members.invite(
        email="new@example.com",
        role_ids=[ROLE_ID],
        access={"scope": "restricted", "campaign_ids": ["c1"]},
    )
    assert _body(routes["invite"]) == {
        "email": "new@example.com",
        "role_ids": [ROLE_ID],
        "access": {"scope": "restricted", "campaign_ids": ["c1"]},
    }
    assert sent.invitation is not None and sent.invitation.id == INVITE_ID

    _assert_member(await aclient.members.update(USER_ID, role_ids=[ROLE_ID]))
    assert (await aclient.members.remove(USER_ID)).message == "member removed"
    assert (await aclient.members.access(USER_ID)).scope == "restricted"
    _assert_member(
        await aclient.members.set_access(
            USER_ID, scope="restricted", campaign_ids=["c1"]
        )
    )
    assert _body(routes["set_access"]) == {
        "scope": "restricted",
        "campaign_ids": ["c1"],
    }

    senders = [s async for s in aclient.members.suggested_senders(campaign_ids=["c9"])]
    assert routes["senders"].calls.last.request.url.params["campaign_ids"] == "c9"
    assert senders[0].name == "Ada"

    roles = [r async for r in aclient.members.list_roles()]
    assert roles[0].name == "SDR"
    created = await aclient.members.create_role(name="SDR", permissions=1543)
    assert _body(routes["create_role"]) == {"name": "SDR", "permissions": 1543}
    assert created.permissions == 1543
    updated = await aclient.members.update_role(ROLE_ID, name="Closer", color="#000")
    assert _body(routes["update_role"]) == {"name": "Closer", "color": "#000"}
    assert updated.id == ROLE_ID
    assert await aclient.members.delete_role(ROLE_ID) is None

    invites = [i async for i in aclient.members.list_invitations()]
    assert "include_expired" not in routes["invitations"].calls.last.request.url.params
    assert invites[0].expired is True
    assert (await aclient.members.cancel_invitation(INVITE_ID)).message == (
        "invitation cancelled"
    )
    assert (await aclient.members.invitation_link(INVITE_ID)).token == "inv_tok_abc"
