"""The ``members`` resource: the workspace's members, roles and invitations.

Maps to the ``/v1/organization`` member, role and invitation routes. Reading members and roles needs
the ``READ_TEAM`` API permission; inviting, changing or removing members,
setting what a member can reach, managing invitations and editing custom
roles needs ``MANAGE_TEAM``. An API key acts here only while the member who
created it still manages the team, and no OAuth application can hold
``MANAGE_TEAM``. Ownership transfer and deleting the workspace stay
session-only.

A member's ``permissions`` (and a role's) is the workspace permission
bitmask, the same integer the dashboard edits.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .._models import BaseModel
from .._pagination import AsyncPaginator, SyncCursorPage
from .._resource import AsyncAPIResource, SyncAPIResource
from .._types import NOT_GIVEN, NotGivenOr, RequestOptions, is_given
from .._utils import drop_not_given

__all__ = [
    "AsyncMembers",
    "InvitationLink",
    "MemberAccess",
    "MemberRole",
    "MemberUser",
    "Members",
    "OrganizationAgencyRef",
    "OrganizationInvitation",
    "OrganizationInvitationSent",
    "OrganizationMember",
    "OrganizationMessage",
    "OrganizationRole",
    "SuggestedSender",
]


class MemberAccess(BaseModel):
    """Which resources a member's (or an invitee's) role applies to.

    ``scope`` is ``workspace`` (everything) or ``restricted`` (only the
    granted campaign folders, campaigns and mailboxes). A folder grants every
    campaign it held when the access was set.
    """

    scope: str | None = None
    campaign_folder_ids: Sequence[str] = []
    campaign_ids: Sequence[str] = []
    email_account_ids: Sequence[str] = []


class MemberRole(BaseModel):
    """A light reference to a role assigned to a member or an invitation."""

    id: str | None = None
    name: str | None = None
    color: str | None = None


class MemberUser(BaseModel):
    """The user behind a membership, as joined onto it."""

    id: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    avatar_url: str | None = None


class OrganizationAgencyRef(BaseModel):
    """The agency a workspace is a client of."""

    id: str | None = None
    name: str | None = None
    can_leave: bool | None = None


class OrganizationMember(BaseModel):
    """One member of the workspace.

    ``role`` is the legacy role name; ``roles`` is every assigned role and
    ``permissions`` the effective permission bitmask across them.
    ``access_scope`` is ``workspace`` or ``restricted``; ``access`` lists the
    grants where the answer carries them, and ``scope_actions`` is what a
    restricted member may do inside them. ``email`` and ``name`` are copied
    from the joined ``user`` for convenience.
    """

    id: str
    organization_id: str | None = None
    user_id: str | None = None
    role: str | None = None
    role_id: str | None = None
    roles: Sequence[MemberRole] = []
    permissions: int | None = None
    invited_by: str | None = None
    invited_at: str | None = None
    accepted_at: str | None = None
    access_scope: str | None = None
    access: MemberAccess | None = None
    scope_actions: int | None = None
    user: MemberUser | None = None
    organization: dict[str, Any] | None = None
    agency: OrganizationAgencyRef | None = None
    email: str | None = None
    name: str | None = None


class OrganizationInvitation(BaseModel):
    """An invitation to join the workspace.

    ``expired`` is set on rows listed with ``include_expired``; such an
    invitation grants nothing and can only be sent again.
    """

    id: str
    organization_id: str | None = None
    email: str | None = None
    role: str | None = None
    role_id: str | None = None
    roles: Sequence[MemberRole] = []
    permissions: int | None = None
    invited_by: str | None = None
    expires_at: str | None = None
    created_at: str | None = None
    access: MemberAccess | None = None
    expired: bool | None = None
    organization: dict[str, Any] | None = None
    invited_by_user: MemberUser | None = None


class OrganizationInvitationSent(BaseModel):
    """The answer to :meth:`Members.invite`."""

    message: str | None = None
    invitation: OrganizationInvitation | None = None


class OrganizationMessage(BaseModel):
    """A confirmation the server answers with, such as ``member removed``."""

    message: str | None = None


class InvitationLink(BaseModel):
    """The token of a pending invitation, for building its accept link."""

    token: str | None = None


class OrganizationRole(BaseModel):
    """A custom role: a named permission set members can be assigned.

    Editing a role writes through to every member holding it.
    ``acts_in_scope`` lets a restricted member holding the role act inside
    their grants, not only read.
    """

    id: str
    organization_id: str | None = None
    name: str | None = None
    description: str | None = None
    color: str | None = None
    permissions: int | None = None
    acts_in_scope: bool | None = None
    member_count: int | None = None
    created_at: str | None = None
    updated_at: str | None = None


class SuggestedSender(BaseModel):
    """A mailbox that sends for some of the campaigns about to be granted."""

    id: str
    email: str | None = None
    name: str | None = None
    campaign_ids: Sequence[str] = []


def _access_body(
    *,
    scope: str,
    campaign_folder_ids: NotGivenOr[Sequence[str]],
    campaign_ids: NotGivenOr[Sequence[str]],
    email_account_ids: NotGivenOr[Sequence[str]],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "scope": scope,
            "campaign_folder_ids": _ids(campaign_folder_ids),
            "campaign_ids": _ids(campaign_ids),
            "email_account_ids": _ids(email_account_ids),
        }
    )


def _ids(value: NotGivenOr[Sequence[str]]) -> Any:
    return list(value) if is_given(value) else NOT_GIVEN


def _invite_body(
    *,
    email: str,
    role_ids: NotGivenOr[Sequence[str]],
    access: NotGivenOr[MemberAccess | dict[str, Any]],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "email": email,
            "role_ids": _ids(role_ids),
            "access": (
                access.model_dump(exclude_none=True)
                if isinstance(access, MemberAccess)
                else access
            ),
        }
    )


def _role_body(
    *,
    name: NotGivenOr[str],
    description: NotGivenOr[str],
    color: NotGivenOr[str],
    permissions: NotGivenOr[int],
    acts_in_scope: NotGivenOr[bool],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "name": name,
            "description": description,
            "color": color,
            "permissions": permissions,
            "acts_in_scope": acts_in_scope,
        }
    )


def _suggest_query(
    campaign_ids: NotGivenOr[Sequence[str]],
    campaign_folder_ids: NotGivenOr[Sequence[str]],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "campaign_ids": (
                ",".join(campaign_ids) if is_given(campaign_ids) else NOT_GIVEN
            ),
            "campaign_folder_ids": (
                ",".join(campaign_folder_ids)
                if is_given(campaign_folder_ids)
                else NOT_GIVEN
            ),
        }
    )


class Members(SyncAPIResource):
    """Members, custom roles and invitations of the workspace."""

    # -- members -------------------------------------------------------------
    def list(
        self, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[OrganizationMember]:
        """List the workspace's members.

        Requires the ``READ_TEAM`` API permission.
        """
        return self._get_api_list(
            "/organization/members", model=OrganizationMember, options=options
        )

    def invite(
        self,
        *,
        email: str,
        role_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        access: NotGivenOr[MemberAccess | dict[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> OrganizationInvitationSent:
        """Invite someone to the workspace by email.

        Requires the ``MANAGE_TEAM`` API permission.

        Args:
            email: The address to invite.
            role_ids: The roles the invitee lands in (at least one).
            access: Restrict the invitee from the moment they join; omit for
                the whole workspace.
        """
        return self._post(
            "/organization/members/invite",
            cast_to=OrganizationInvitationSent,
            body=_invite_body(email=email, role_ids=role_ids, access=access),
            options=options,
        )

    def update(
        self,
        user_id: str,
        *,
        role_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> OrganizationMember:
        """Replace a member's roles.

        Requires the ``MANAGE_TEAM`` API permission.

        Args:
            user_id: The member's user id.
            role_ids: The full set of roles the member holds afterwards.
        """
        return self._patch(
            f"/organization/members/{user_id}",
            cast_to=OrganizationMember,
            body={"role_ids": list(role_ids)},
            options=options,
        )

    def remove(
        self, user_id: str, *, options: RequestOptions | None = None
    ) -> OrganizationMessage:
        """Remove a member from the workspace.

        Requires the ``MANAGE_TEAM`` API permission.
        """
        return self._delete(
            f"/organization/members/{user_id}",
            cast_to=OrganizationMessage,
            options=options,
        )

    def access(
        self, user_id: str, *, options: RequestOptions | None = None
    ) -> MemberAccess:
        """Read which campaigns, folders and mailboxes a member can reach.

        Requires the ``MANAGE_TEAM`` API permission.
        """
        return self._get(
            f"/organization/members/{user_id}/access",
            cast_to=MemberAccess,
            options=options,
        )

    def set_access(
        self,
        user_id: str,
        *,
        scope: str,
        campaign_folder_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        email_account_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> OrganizationMember:
        """Set which resources a member's roles apply to.

        Requires the ``MANAGE_TEAM`` API permission.

        Args:
            scope: ``workspace`` for everything, or ``restricted`` for only
                the granted resources.
            campaign_folder_ids: Folders whose campaigns (as of now) are
                granted.
            campaign_ids: Campaigns granted directly.
            email_account_ids: Mailboxes granted.
        """
        return self._put(
            f"/organization/members/{user_id}/access",
            cast_to=OrganizationMember,
            body=_access_body(
                scope=scope,
                campaign_folder_ids=campaign_folder_ids,
                campaign_ids=campaign_ids,
                email_account_ids=email_account_ids,
            ),
            options=options,
        )

    def suggested_senders(
        self,
        *,
        campaign_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_folder_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[SuggestedSender]:
        """List the mailboxes that send for campaigns you are about to grant.

        Useful before :meth:`set_access`, so a restricted member can
        also reach the senders of their campaigns. Requires the
        ``MANAGE_TEAM`` API permission.
        """
        return self._get_api_list(
            "/organization/access/suggested-senders",
            model=SuggestedSender,
            query=_suggest_query(campaign_ids, campaign_folder_ids),
            options=options,
        )

    # -- roles ---------------------------------------------------------------
    def list_roles(
        self, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[OrganizationRole]:
        """List the workspace's roles.

        Requires the ``READ_TEAM`` API permission.
        """
        return self._get_api_list(
            "/organization/roles", model=OrganizationRole, options=options
        )

    def create_role(
        self,
        *,
        name: str,
        permissions: int,
        description: NotGivenOr[str] = NOT_GIVEN,
        color: NotGivenOr[str] = NOT_GIVEN,
        acts_in_scope: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> OrganizationRole:
        """Create a custom role.

        Requires the ``MANAGE_TEAM`` API permission.

        Args:
            name: The role's name.
            permissions: The workspace permission bitmask the role grants.
            description: A note shown beside the role.
            color: The chip colour.
            acts_in_scope: Let a restricted member holding the role act
                inside their grants, not only read.
        """
        return self._post(
            "/organization/roles",
            cast_to=OrganizationRole,
            body=_role_body(
                name=name,
                description=description,
                color=color,
                permissions=permissions,
                acts_in_scope=acts_in_scope,
            ),
            options=options,
        )

    def update_role(
        self,
        role_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        color: NotGivenOr[str] = NOT_GIVEN,
        permissions: NotGivenOr[int] = NOT_GIVEN,
        acts_in_scope: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> OrganizationRole:
        """Edit a custom role; the change reaches every member holding it.

        Requires the ``MANAGE_TEAM`` API permission.
        """
        return self._patch(
            f"/organization/roles/{role_id}",
            cast_to=OrganizationRole,
            body=_role_body(
                name=name,
                description=description,
                color=color,
                permissions=permissions,
                acts_in_scope=acts_in_scope,
            ),
            options=options,
        )

    def delete_role(
        self, role_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Delete a custom role.

        Requires the ``MANAGE_TEAM`` API permission.
        """
        self._delete(
            f"/organization/roles/{role_id}", cast_to=type(None), options=options
        )

    # -- invitations ---------------------------------------------------------
    def list_invitations(
        self,
        *,
        include_expired: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[OrganizationInvitation]:
        """List pending invitations.

        Requires the ``MANAGE_TEAM`` API permission.

        Args:
            include_expired: Also list expired invitations, to send again.
        """
        return self._get_api_list(
            "/organization/invitations",
            model=OrganizationInvitation,
            query=drop_not_given({"include_expired": include_expired}),
            options=options,
        )

    def cancel_invitation(
        self, invitation_id: str, *, options: RequestOptions | None = None
    ) -> OrganizationMessage:
        """Cancel a pending invitation.

        Requires the ``MANAGE_TEAM`` API permission.
        """
        return self._delete(
            f"/organization/invitations/{invitation_id}",
            cast_to=OrganizationMessage,
            options=options,
        )

    def invitation_link(
        self, invitation_id: str, *, options: RequestOptions | None = None
    ) -> InvitationLink:
        """Read a pending invitation's token, to share its accept link.

        Requires the ``MANAGE_TEAM`` API permission.
        """
        return self._get(
            f"/organization/invitations/{invitation_id}/link",
            cast_to=InvitationLink,
            options=options,
        )


class AsyncMembers(AsyncAPIResource):
    """Async twin of :class:`Members`."""

    def list(
        self, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[OrganizationMember]:
        """List the workspace's members. Requires ``READ_TEAM``."""
        return self._get_api_list(
            "/organization/members", model=OrganizationMember, options=options
        )

    async def invite(
        self,
        *,
        email: str,
        role_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        access: NotGivenOr[MemberAccess | dict[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> OrganizationInvitationSent:
        """Invite someone to the workspace. Requires ``MANAGE_TEAM``."""
        return await self._post(
            "/organization/members/invite",
            cast_to=OrganizationInvitationSent,
            body=_invite_body(email=email, role_ids=role_ids, access=access),
            options=options,
        )

    async def update(
        self,
        user_id: str,
        *,
        role_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> OrganizationMember:
        """Replace a member's roles. Requires ``MANAGE_TEAM``."""
        return await self._patch(
            f"/organization/members/{user_id}",
            cast_to=OrganizationMember,
            body={"role_ids": list(role_ids)},
            options=options,
        )

    async def remove(
        self, user_id: str, *, options: RequestOptions | None = None
    ) -> OrganizationMessage:
        """Remove a member from the workspace. Requires ``MANAGE_TEAM``."""
        return await self._delete(
            f"/organization/members/{user_id}",
            cast_to=OrganizationMessage,
            options=options,
        )

    async def access(
        self, user_id: str, *, options: RequestOptions | None = None
    ) -> MemberAccess:
        """Read what a member can reach. Requires ``MANAGE_TEAM``."""
        return await self._get(
            f"/organization/members/{user_id}/access",
            cast_to=MemberAccess,
            options=options,
        )

    async def set_access(
        self,
        user_id: str,
        *,
        scope: str,
        campaign_folder_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        email_account_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> OrganizationMember:
        """Set which resources a member's roles apply to. Requires ``MANAGE_TEAM``."""
        return await self._put(
            f"/organization/members/{user_id}/access",
            cast_to=OrganizationMember,
            body=_access_body(
                scope=scope,
                campaign_folder_ids=campaign_folder_ids,
                campaign_ids=campaign_ids,
                email_account_ids=email_account_ids,
            ),
            options=options,
        )

    def suggested_senders(
        self,
        *,
        campaign_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_folder_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[SuggestedSender]:
        """List the senders of campaigns about to be granted. Requires ``MANAGE_TEAM``."""
        return self._get_api_list(
            "/organization/access/suggested-senders",
            model=SuggestedSender,
            query=_suggest_query(campaign_ids, campaign_folder_ids),
            options=options,
        )

    def list_roles(
        self, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[OrganizationRole]:
        """List the workspace's roles. Requires ``READ_TEAM``."""
        return self._get_api_list(
            "/organization/roles", model=OrganizationRole, options=options
        )

    async def create_role(
        self,
        *,
        name: str,
        permissions: int,
        description: NotGivenOr[str] = NOT_GIVEN,
        color: NotGivenOr[str] = NOT_GIVEN,
        acts_in_scope: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> OrganizationRole:
        """Create a custom role. Requires ``MANAGE_TEAM``."""
        return await self._post(
            "/organization/roles",
            cast_to=OrganizationRole,
            body=_role_body(
                name=name,
                description=description,
                color=color,
                permissions=permissions,
                acts_in_scope=acts_in_scope,
            ),
            options=options,
        )

    async def update_role(
        self,
        role_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        color: NotGivenOr[str] = NOT_GIVEN,
        permissions: NotGivenOr[int] = NOT_GIVEN,
        acts_in_scope: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> OrganizationRole:
        """Edit a custom role. Requires ``MANAGE_TEAM``."""
        return await self._patch(
            f"/organization/roles/{role_id}",
            cast_to=OrganizationRole,
            body=_role_body(
                name=name,
                description=description,
                color=color,
                permissions=permissions,
                acts_in_scope=acts_in_scope,
            ),
            options=options,
        )

    async def delete_role(
        self, role_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Delete a custom role. Requires ``MANAGE_TEAM``."""
        await self._delete(
            f"/organization/roles/{role_id}", cast_to=type(None), options=options
        )

    def list_invitations(
        self,
        *,
        include_expired: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[OrganizationInvitation]:
        """List pending invitations. Requires ``MANAGE_TEAM``."""
        return self._get_api_list(
            "/organization/invitations",
            model=OrganizationInvitation,
            query=drop_not_given({"include_expired": include_expired}),
            options=options,
        )

    async def cancel_invitation(
        self, invitation_id: str, *, options: RequestOptions | None = None
    ) -> OrganizationMessage:
        """Cancel a pending invitation. Requires ``MANAGE_TEAM``."""
        return await self._delete(
            f"/organization/invitations/{invitation_id}",
            cast_to=OrganizationMessage,
            options=options,
        )

    async def invitation_link(
        self, invitation_id: str, *, options: RequestOptions | None = None
    ) -> InvitationLink:
        """Read a pending invitation's token. Requires ``MANAGE_TEAM``."""
        return await self._get(
            f"/organization/invitations/{invitation_id}/link",
            cast_to=InvitationLink,
            options=options,
        )
