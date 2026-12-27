"""The ``social`` resource: the ``/v1/social`` route group.

The social add-on runs LinkedIn, Instagram, WhatsApp, Telegram and Facebook
accounts through GraphKit on the instance's store connection. It covers
connecting and configuring the accounts, their conversations, voice note
recordings for campaign steps, and LinkedIn lead search with import into
contacts.

Reading needs the ``READ_SOCIAL`` API permission and changing anything needs
``MANAGE_SOCIAL``. The member behind the key also needs a member permission,
checked on every request: ``manage_emails`` for status, accounts and
connections; ``view_contacts`` for lead search and saved searches
(``manage_contacts`` to import results); ``access_unibox`` for conversations;
and ``manage_campaigns`` for voice note recordings. Connecting an account,
removing one, and linking or unlinking a GraphKit workspace also need
``manage_billing``, because connecting charges the account's first month.

Connecting is a session. :meth:`Social.create_connection` starts it (pass
``acknowledged=True``, and ``accept=True`` when :meth:`Social.connect_quote`
says it is not ``free``), then :meth:`Social.sign_in` sends the credentials
and :meth:`Social.answer_checkpoint` answers any check the network asks for.
A QR code or pairing code rotates and the session moves on once it is used,
so poll :meth:`Social.retrieve_connection` about every 2 seconds, or listen
for the ``SOCIAL_CONNECTION_UPDATED`` gateway event. A session that ends
``failed``, ``cancelled`` or ``expired`` refunds its charge.

Amounts are in micros (1 USD is 1,000,000). When the instance has no GraphKit
connection, :meth:`Social.status` answers ``available=False`` and every other
route answers ``503`` ``social_unavailable``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, cast

from pydantic import Field

from .._models import BaseModel
from .._pagination import AsyncPaginator, SyncCursorPage
from .._resource import AsyncAPIResource, SyncAPIResource
from .._types import NOT_GIVEN, NotGiven, NotGivenOr, RequestOptions
from .._utils import drop_not_given

__all__ = [
    "AsyncSocial",
    "Social",
    "SocialAIChange",
    "SocialAIQuery",
    "SocialAccount",
    "SocialAccountBilling",
    "SocialAccountRef",
    "SocialAction",
    "SocialAudio",
    "SocialCampaignRef",
    "SocialCampaignStats",
    "SocialCapability",
    "SocialCapacity",
    "SocialCapacityAction",
    "SocialCapacityCampaign",
    "SocialCapacityQueued",
    "SocialChannel",
    "SocialChannelStats",
    "SocialChannels",
    "SocialCheckpoint",
    "SocialCheckpointChoice",
    "SocialCompany",
    "SocialConnectQuote",
    "SocialConnectResult",
    "SocialConnectSession",
    "SocialContactActivity",
    "SocialConversation",
    "SocialCookieNames",
    "SocialError",
    "SocialExperience",
    "SocialHit",
    "SocialHitMarks",
    "SocialImport",
    "SocialImportResult",
    "SocialInmailCredits",
    "SocialInsights",
    "SocialLinkStart",
    "SocialLinkedWorkspace",
    "SocialMessage",
    "SocialParticipant",
    "SocialPerson",
    "SocialPrice",
    "SocialProfile",
    "SocialProfileRelation",
    "SocialQuery",
    "SocialQueryValue",
    "SocialReach",
    "SocialReachReason",
    "SocialSavedSearch",
    "SocialSearchCatalog",
    "SocialSearchPage",
    "SocialSearchUsage",
    "SocialStatus",
    "SocialTypeahead",
    "SocialTypeaheadItem",
    "SocialUsage",
    "SocialVoiceState",
    "SocialWarmup",
    "SocialWorkingHours",
]


# ---------------------------------------------------------------------------
# Models: status, channels, link
# ---------------------------------------------------------------------------


class SocialLinkedWorkspace(BaseModel):
    """The GraphKit workspace linked to this Warmbly workspace."""

    name: str | None = None


class SocialPrice(BaseModel):
    """One account's monthly price.

    ``tier`` is ``standard``, ``agency`` or ``agency_pro``; one price covers
    every channel. ``included_accounts`` is how many accounts the workspace's
    plan covers in total, ``None`` when it covers none.
    """

    monthly_micros: int | None = None
    tier: str | None = None
    included_accounts: int | None = None


class SocialStatus(BaseModel):
    """Whether the workspace can use social accounts, and how they are billed.

    ``mode`` is ``none``, ``managed`` (accounts Warmbly bills per seat) or
    ``linked`` (the workspace's own GraphKit workspace). ``buy_blocked_reason``
    is ``plan_required`` or ``partner_managed`` when ``can_buy`` is ``False``.
    ``accounts`` counts the connected accounts. ``metered`` is ``False`` on an
    instance that charges nothing for seats. ``acknowledgement_version`` is the
    version of the automation terms a connection acknowledges. ``stale`` is
    ``True`` when GraphKit did not answer in time and the figures are the last
    ones Warmbly saw.
    """

    available: bool | None = None
    stale: bool | None = None
    mode: str | None = None
    linked_workspace: SocialLinkedWorkspace | None = None
    linked_at: str | None = None
    can_buy: bool | None = None
    buy_blocked_reason: str | None = None
    price: SocialPrice | None = None
    acknowledgement_version: str | None = None
    accounts: int | None = None
    metered: bool | None = None


class SocialCookieNames(BaseModel):
    """The cookies a cookie sign-in takes on a channel."""

    required: Sequence[str] = []
    optional: Sequence[str] = []


class SocialChannel(BaseModel):
    """What one channel offers, and its limits.

    ``auth_methods`` holds ``password``, ``cookie``, ``qr`` or
    ``pairing_code``. ``actions`` are the campaign step actions the channel
    offers (``invite``, ``message``, ``inmail``, ``voice_note``,
    ``profile_visit``, ``follow``, ``like_post``, ``comment_post``,
    ``endorse``, ``withdraw_invite``) and ``signals`` what a branch can check.
    A channel with ``consent_required`` needs one of ``consent_bases`` on the
    contact before a message.
    """

    channel: str | None = None
    label: str | None = None
    auth_methods: Sequence[str] = []
    cookie_names: SocialCookieNames | None = None
    actions: Sequence[str] = []
    signals: Sequence[str] = []
    consent_required: bool | None = None
    consent_bases: Sequence[str] = []
    message_max_chars: int | None = None
    comment_max_chars: int | None = None
    voice_note_max_seconds: int | None = None
    voice_script_max_chars: int | None = None
    invite_note_max_chars: int | None = None
    inmail_subject_max_chars: int | None = None
    inmail_body_max_chars: int | None = None
    reactions: Sequence[str] = []
    max_post_age_days: int | None = None


class SocialChannels(BaseModel):
    """The channel catalog, one entry per channel in ``channels``."""

    channels: Sequence[SocialChannel] = []


class SocialLinkStart(BaseModel):
    """GraphKit's page where the customer approves linking a workspace they administer.

    ``session_id`` is what :meth:`Social.complete_link` takes, for a client
    that cannot receive the page's return. An older server omits it.
    """

    url: str | None = None
    session_id: str | None = None
    expires_at: str | None = None


# ---------------------------------------------------------------------------
# Models: accounts and connections
# ---------------------------------------------------------------------------


class SocialCapability(BaseModel):
    """Whether the account can run one action, and why not."""

    supported: bool | None = None
    reason: str | None = None


class SocialVoiceState(BaseModel):
    """Whether the account can send written voice notes."""

    available: bool | None = None


class SocialWorkingHours(BaseModel):
    """When the account acts: ``days`` (0 is Sunday) between ``start`` and ``end`` (``HH:MM``)."""

    days: Sequence[int] = []
    start: str | None = None
    end: str | None = None


class SocialWarmup(BaseModel):
    """The account's warm-up: ``percent`` of its limits until ``ends_on``."""

    enabled: bool | None = None
    percent: int | None = None
    ends_on: str | None = None


class SocialUsage(BaseModel):
    """What one action used today and this week, against its limits."""

    action: str | None = None
    today: int | None = None
    daily_limit: int | None = None
    week: int | None = None
    weekly_limit: int | None = None


class SocialInmailCredits(BaseModel):
    """A LinkedIn account's InMail credits per licence; ``None`` where it has none."""

    classic: int | None = None
    sales_navigator: int | None = None
    recruiter: int | None = None


class SocialAccountBilling(BaseModel):
    """How the account is paid for: ``mode`` is ``store`` (Warmbly bills it) or ``linked``.

    ``included`` is ``True`` when the workspace's plan covers the account.
    """

    mode: str | None = None
    monthly_micros: int | None = None
    included: bool | None = None
    paid_through: str | None = None
    unpaid_since: str | None = None


class SocialAccount(BaseModel):
    """One connected social account.

    ``status`` is ``connecting``, ``active``, ``reconnect_required``,
    ``restricted``, ``paused``, ``disconnected`` or ``removed``.
    ``limits``, ``weekly_limits``, ``limit_ceilings`` (daily) and
    ``weekly_limit_ceilings`` are maps keyed by action type, holding only the
    channel's actions. ``licences`` and ``inmail_credits`` are LinkedIn only.
    ``invite_pause`` is why LinkedIn invitations are paused on an account that
    otherwise stays ``active``; :meth:`Social.resume_invites` lifts it.
    """

    id: str
    channel: str | None = None
    status: str | None = None
    status_reason: str | None = None
    invite_pause: str | None = None
    display_name: str | None = None
    headline: str | None = None
    avatar_url: str | None = None
    profile_url: str | None = None
    public_id: str | None = None
    licences: Sequence[str] = []
    limits: dict[str, int] = {}
    weekly_limits: dict[str, int] = {}
    limit_ceilings: dict[str, int] = {}
    weekly_limit_ceilings: dict[str, int] = {}
    capabilities: dict[str, SocialCapability] = {}
    voice: SocialVoiceState | None = None
    working_hours: SocialWorkingHours | None = None
    timezone: str | None = None
    warmup: SocialWarmup | None = None
    usage: Sequence[SocialUsage] = []
    inmail_credits: SocialInmailCredits | None = None
    pending_invites: int | None = None
    acceptance_rate: float | None = None
    withdraw_invites_after_days: int | None = None
    billing: SocialAccountBilling | None = None
    connected_by: str | None = None
    connected_at: str | None = None
    updated_at: str | None = None


class SocialConnectQuote(BaseModel):
    """What connecting an account costs now.

    ``payment`` is the store's payment preview (``balance_micros``,
    ``from_balance_micros``, ``card_charge_micros``, ``balance_after_micros``,
    ``card``, ``needs_payment_method``, ``auto_reload``). A reconnect, a linked
    workspace and an instance that charges nothing are ``free``. ``included``
    is ``True`` when the plan covers the account; a quote does not reserve it.
    """

    monthly_micros: int | None = None
    tier: str | None = None
    due_now_micros: int | None = None
    payment: dict[str, Any] | None = None
    free: bool | None = None
    included: bool | None = None


class SocialCapacityAction(BaseModel):
    """One action type's limits and use on an account."""

    type: str | None = None
    daily_limit: int | None = Field(default=None, alias="dailyLimit")
    used: int | None = None
    remaining: int | None = None
    weekly_limit: int | None = Field(default=None, alias="weeklyLimit")
    weekly_used: int | None = Field(default=None, alias="weeklyUsed")


class SocialCapacityCampaign(BaseModel):
    """One campaign's share of an account's day for one action.

    ``campaign_id`` is ``other`` for campaigns outside this workspace.
    ``expected_today`` and ``previous_expected_today`` both include actions
    already used; comparing them shows what a previewed launch changes.
    """

    campaign_id: str | None = Field(default=None, alias="campaignId")
    name: str | None = None
    priority: str | None = None
    allocation_mode: str | None = Field(default=None, alias="allocationMode")
    allocation_weight: int | None = Field(default=None, alias="allocationWeight")
    reserved_slots: int | None = Field(default=None, alias="reservedSlots")
    action: str | None = None
    used: int | None = None
    expected_today: int | None = Field(default=None, alias="expectedToday")
    previous_expected_today: int | None = Field(
        default=None, alias="previousExpectedToday"
    )
    demand: int | None = None
    next_at: str | None = Field(default=None, alias="nextAt")
    reason: str | None = None


class SocialCapacityQueued(BaseModel):
    """One estimated upcoming action."""

    campaign_id: str | None = Field(default=None, alias="campaignId")
    name: str | None = None
    action: str | None = None
    follow_up: bool | None = Field(default=None, alias="followUp")
    at: str | None = None


class SocialCapacity(BaseModel):
    """How a social account's day is shared between campaigns.

    ``status`` is the account's status and ``as_of`` when the figures were
    read. The API sends these keys in camelCase; the attributes are
    snake_case.
    """

    account_id: str | None = Field(default=None, alias="accountId")
    timezone: str | None = None
    as_of: str | None = Field(default=None, alias="asOf")
    status: str | None = None
    actions: Sequence[SocialCapacityAction] = []
    campaigns: Sequence[SocialCapacityCampaign] = []
    queue: Sequence[SocialCapacityQueued] = []


class SocialCheckpointChoice(BaseModel):
    """One option a checkpoint offers."""

    id: str | None = None
    label: str | None = None
    description: str | None = None
    attempts_remaining: int | None = None


class SocialCheckpoint(BaseModel):
    """A check the network asks for during a sign-in.

    For a ``qr_code`` or ``pairing_code`` checkpoint, ``qr_code`` is the
    payload to render or ``pairing_code`` the code to enter on the phone; both
    rotate until ``expires_at``. A ``loading`` checkpoint takes no answer and
    moves on by itself. Both codes sign the account in, so they are kept out
    of ``repr``.
    """

    type: str | None = None
    delivery: str | None = None
    choices: Sequence[SocialCheckpointChoice] = []
    attempts_remaining: int | None = None
    last_error: str | None = None
    captcha_key: str | None = None
    captcha_data: str | None = None
    qr_code: str | None = Field(default=None, repr=False)
    pairing_code: str | None = Field(default=None, repr=False)
    expires_at: str | None = None


class SocialError(BaseModel):
    """Why a connect session failed."""

    code: str | None = None
    message: str | None = None
    retryable: bool | None = None


class SocialConnectSession(BaseModel):
    """One connect or reconnect.

    ``kind`` is ``connect`` or ``reconnect``; ``status`` is ``sign_in``,
    ``checkpoint``, ``succeeded``, ``failed``, ``cancelled`` or ``expired``.
    ``account`` is set once it succeeded.
    """

    id: str
    kind: str | None = None
    channel: str | None = None
    method: str | None = None
    status: str | None = None
    checkpoint: SocialCheckpoint | None = None
    can_resend: bool | None = None
    account: SocialAccount | None = None
    error: SocialError | None = None
    expires_at: str | None = None
    created_at: str | None = None


class SocialConnectResult(BaseModel):
    """A started connection and what it charged now."""

    session: SocialConnectSession | None = None
    charged_micros: int | None = None


class SocialAudio(BaseModel):
    """An uploaded voice note recording, named by ``id`` in a step's ``voice``."""

    id: str
    duration_seconds: int | None = None
    content_type: str | None = None
    created_at: str | None = None


# ---------------------------------------------------------------------------
# Models: lead search
# ---------------------------------------------------------------------------


class SocialSearchCatalog(BaseModel):
    """The lead search sources, each with its groups, filters and cap, in ``data``."""

    data: Sequence[dict[str, Any]] = []


class SocialPerson(BaseModel):
    """A LinkedIn person."""

    provider_id: str | None = None
    public_id: str | None = None
    full_name: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    headline: str | None = None
    location: str | None = None
    profile_url: str | None = None
    picture_url: str | None = None
    network_distance: str | None = None
    premium: bool | None = None
    open_profile: bool | None = None
    can_inmail: bool | None = None


class SocialCompany(BaseModel):
    """A LinkedIn company. ``headcount`` is passed through as the network sends it."""

    provider_id: str | None = None
    name: str | None = None
    industry: str | None = None
    headcount: Any = None
    location: str | None = None
    website: str | None = None
    linkedin_url: str | None = None
    logo_url: str | None = None


class SocialInsights(BaseModel):
    """Signals about a search hit."""

    current_title: str | None = None
    current_company: str | None = None
    current_company_id: str | None = None
    position_started_on: str | None = None
    company_started_on: str | None = None
    industry: str | None = None
    shared_connections: int | None = None
    recently_hired: bool | None = None
    recently_promoted: bool | None = None
    posted_recently: bool | None = None
    viewed_your_profile: bool | None = None
    follows_company: bool | None = None
    past_colleague: bool | None = None
    open_to_work: bool | None = None


class SocialReachReason(BaseModel):
    """One reason behind a reach score."""

    code: str | None = None
    label: str | None = None
    weight: int | None = None


class SocialReach(BaseModel):
    """How reachable a hit is."""

    score: int | None = None
    level: str | None = None
    reasons: Sequence[SocialReachReason] = []


class SocialCampaignRef(BaseModel):
    """A campaign a contact is in."""

    id: str
    name: str | None = None
    status: str | None = None


class SocialHitMarks(BaseModel):
    """What Warmbly already did with a search hit.

    ``outreach`` is ``none``, ``invite_pending``, ``connected``, ``messaged``
    or ``replied``. ``company_contacts`` counts the workspace's contacts at
    the hit's company.
    """

    contact_id: str | None = None
    campaigns: Sequence[SocialCampaignRef] = []
    outreach: str | None = None
    company_contacts: int | None = None


class SocialHit(BaseModel):
    """One lead search result. ``key`` names it to :meth:`Social.import_leads`."""

    key: str | None = None
    person: SocialPerson | None = None
    company: SocialCompany | None = None
    insights: SocialInsights | None = None
    reach: SocialReach | None = None
    warmbly: SocialHitMarks | None = None


class SocialAccountRef(BaseModel):
    """The account a search ran from."""

    id: str
    display_name: str | None = None


class SocialSearchUsage(BaseModel):
    """The searching account's daily search allowance."""

    used: int | None = None
    limit: int | None = None
    remaining: int | None = None
    resets_at: str | None = None


class SocialSearchPage(BaseModel):
    """One page of lead search results.

    Pass ``next_cursor`` back as ``cursor`` for the next page; it is ``None``
    on the last one, with ``end_reason`` saying why. ``cap`` is how many
    results the source returns at most, and ``linkedin_url`` opens the same
    search on LinkedIn.
    """

    data: Sequence[SocialHit] = []
    next_cursor: str | None = None
    total: int | None = None
    cap: int | None = None
    end_reason: str | None = None
    account: SocialAccountRef | None = None
    usage: SocialSearchUsage | None = None
    linkedin_url: str | None = None


class SocialTypeaheadItem(BaseModel):
    """One filter value suggestion."""

    id: str | None = None
    name: str | None = None
    label: str | None = None


class SocialTypeahead(BaseModel):
    """Filter value suggestions, in ``data``."""

    data: Sequence[SocialTypeaheadItem] = []


class SocialQuery(BaseModel):
    """A lead search query parsed from a LinkedIn search address."""

    query: dict[str, Any] | None = None


class SocialQueryValue(BaseModel):
    """One value an AI change sets on a filter."""

    id: str | None = None
    text: str | None = None
    exclude: bool | None = None


class SocialAIChange(BaseModel):
    """One filter change the search builder made."""

    filter: str | None = None
    action: str | None = None
    values: Sequence[SocialQueryValue] = []


class SocialAIQuery(BaseModel):
    """A query the AI search builder wrote, and what it cost the AI balance."""

    query: dict[str, Any] | None = None
    summary: str | None = None
    changes: Sequence[SocialAIChange] = []
    assumptions: Sequence[str] = []
    unresolved: Any = None
    suggestions: Sequence[str] = []
    cost_micros: int | None = None


class SocialImportResult(BaseModel):
    """What adding search results to contacts did.

    A person already a contact, matched by their LinkedIn handle, is updated
    (or kept with ``skip_existing``); a person with no contact is skipped and
    counted in ``no_email``. With ``find_emails=True`` the import runs in the
    background instead, and only ``import_id`` is set: follow it with
    :meth:`Social.retrieve_import` or the ``SOCIAL_IMPORT_UPDATED`` event.
    """

    created: int | None = None
    updated: int | None = None
    skipped: int | None = None
    no_email: int | None = None
    contact_ids: Sequence[str] = []
    import_id: str | None = None


class SocialImport(BaseModel):
    """A LinkedIn import that looks up work emails in the background.

    ``status`` is ``queued``, ``running``, ``done`` or ``failed``. ``error``
    is set when it failed or stopped looking up addresses early; the people
    it reached are imported either way.
    """

    id: str
    status: str | None = None
    total: int | None = None
    processed: int | None = None
    created: int | None = None
    updated: int | None = None
    skipped: int | None = None
    no_email: int | None = None
    emails_found: int | None = None
    contact_ids: Sequence[str] = []
    error: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class SocialSavedSearch(BaseModel):
    """A named LinkedIn lead search."""

    id: str
    name: str | None = None
    query: dict[str, Any] | None = None
    created_by: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class SocialProfileRelation(BaseModel):
    """How the searching account relates to a profile."""

    network_distance: str | None = None
    invitation_pending: bool | None = None
    is_following: bool | None = None


class SocialExperience(BaseModel):
    """One position on a profile; ``ended_on`` is ``None`` for a current one."""

    title: str | None = None
    company: str | None = None
    started_on: str | None = None
    ended_on: str | None = None


class SocialProfile(BaseModel):
    """One profile on the account's channel."""

    person: SocialPerson | None = None
    summary: str | None = None
    current_title: str | None = None
    current_company: str | None = None
    industry: str | None = None
    follower_count: int | None = None
    relation: SocialProfileRelation | None = None
    experience: Sequence[SocialExperience] = []


# ---------------------------------------------------------------------------
# Models: conversations, activity, campaigns
# ---------------------------------------------------------------------------


class SocialParticipant(BaseModel):
    """The other side of a conversation."""

    provider_id: str | None = None
    public_id: str | None = None
    full_name: str | None = None
    headline: str | None = None
    profile_url: str | None = None
    picture_url: str | None = None


class SocialConversation(BaseModel):
    """One synced conversation; ``contact_id`` is set when the participant is a contact."""

    id: str
    account_id: str | None = None
    channel: str | None = None
    contact_id: str | None = None
    participant: SocialParticipant | None = None
    kind: str | None = None
    unread_count: int | None = None
    last_message_at: str | None = None
    last_message_preview: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class SocialMessage(BaseModel):
    """One message of a conversation; ``direction`` is ``inbound`` or ``outbound``."""

    id: str
    conversation_id: str | None = None
    channel: str | None = None
    direction: str | None = None
    body: str | None = None
    sent_at: str | None = None
    status: str | None = None
    kind: str | None = None
    sent_by: str | None = None
    created_at: str | None = None


class SocialAction(BaseModel):
    """One social campaign step for one contact.

    ``type`` is one of the channel's actions and ``status`` is ``pending``,
    ``queued``, ``running``, ``succeeded``, ``skipped``, ``failed``,
    ``cancelled`` or ``expired``. A skipped step carries ``skip_reason`` and a
    failed one ``error_code``.
    """

    id: str
    account_id: str | None = None
    campaign_id: str | None = None
    campaign_name: str | None = None
    contact_id: str | None = None
    step_id: str | None = None
    channel: str | None = None
    type: str | None = None
    status: str | None = None
    skip_reason: str | None = None
    error_code: str | None = None
    queued_at: str | None = None
    completed_at: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class SocialContactActivity(BaseModel):
    """A contact's social campaign steps (newest first) and conversations."""

    actions: Sequence[SocialAction] = []
    conversations: Sequence[SocialConversation] = []


class SocialChannelStats(BaseModel):
    """One channel's part of a campaign's social analytics."""

    actions_sent: int | None = None
    replies: int | None = None


class SocialCampaignStats(BaseModel):
    """The social half of a campaign's analytics, over all time."""

    invites_sent: int | None = None
    invites_accepted: int | None = None
    acceptance_rate: float | None = None
    messages_sent: int | None = None
    inmails_sent: int | None = None
    voice_notes_sent: int | None = None
    replies: int | None = None
    by_channel: dict[str, SocialChannelStats] = {}


# ---------------------------------------------------------------------------
# Body helpers
# ---------------------------------------------------------------------------


def _mapping(value: NotGivenOr[Mapping[str, Any]]) -> NotGivenOr[dict[str, Any]]:
    return value if isinstance(value, NotGiven) else dict(value)


def _list(value: NotGivenOr[Sequence[str]]) -> NotGivenOr[list[str]]:
    return value if isinstance(value, NotGiven) else list(value)


def _send_once(options: RequestOptions | None) -> RequestOptions:
    """Options that never resend: the server keeps no copy to answer a repeat with."""
    merged = cast(RequestOptions, dict(options or {}))
    merged.setdefault("max_retries", 0)
    return merged


def _connection_body(
    *,
    channel: NotGivenOr[str],
    account_id: NotGivenOr[str],
    timezone: NotGivenOr[str],
    accept: NotGivenOr[bool],
    acknowledged: bool,
) -> dict[str, object]:
    return drop_not_given(
        {
            "channel": channel,
            "account_id": account_id,
            "timezone": timezone,
            "accept": accept,
            "acknowledged": acknowledged,
        }
    )


def _sign_in_body(
    *,
    method: str,
    username: NotGivenOr[str],
    password: NotGivenOr[str],
    cookies: NotGivenOr[Mapping[str, str]],
    phone_number: NotGivenOr[str],
    two_factor_password: NotGivenOr[str],
    recruiter: NotGivenOr[bool],
    country: NotGivenOr[str],
) -> dict[str, object]:
    return drop_not_given(
        {
            "method": method,
            "username": username,
            "password": password,
            "cookies": _mapping(cookies),
            "phone_number": phone_number,
            "two_factor_password": two_factor_password,
            "recruiter": recruiter,
            "country": country,
        }
    )


def _answer_body(
    *,
    code: NotGivenOr[str],
    choice: NotGivenOr[str],
    choices: NotGivenOr[Sequence[str]],
    two_factor_password: NotGivenOr[str],
    secret: NotGivenOr[str],
) -> dict[str, object]:
    return drop_not_given(
        {
            "code": code,
            "choice": choice,
            "choices": _list(choices),
            "two_factor_password": two_factor_password,
            "secret": secret,
        }
    )


def _account_patch_body(
    *,
    limits: NotGivenOr[Mapping[str, int]],
    weekly_limits: NotGivenOr[Mapping[str, int]],
    working_hours: NotGivenOr[Mapping[str, Any]],
    timezone: NotGivenOr[str],
    warmup: NotGivenOr[Mapping[str, Any]],
    withdraw_invites_after_days: NotGivenOr[int],
) -> dict[str, object]:
    return drop_not_given(
        {
            "limits": _mapping(limits),
            "weekly_limits": _mapping(weekly_limits),
            "working_hours": _mapping(working_hours),
            "timezone": timezone,
            "warmup": _mapping(warmup),
            "withdraw_invites_after_days": withdraw_invites_after_days,
        }
    )


def _search_body(
    *,
    query: Mapping[str, Any],
    account_id: NotGivenOr[str],
    cursor: NotGivenOr[str],
    limit: NotGivenOr[int],
) -> dict[str, object]:
    return drop_not_given(
        {
            "account_id": account_id,
            "query": dict(query),
            "cursor": cursor,
            "limit": limit,
        }
    )


def _ai_body(
    *,
    prompt: str,
    source: NotGivenOr[str],
    current_query: NotGivenOr[Mapping[str, Any]],
) -> dict[str, object]:
    return drop_not_given(
        {
            "prompt": prompt,
            "source": source,
            "current_query": _mapping(current_query),
        }
    )


def _import_body(
    *,
    query: Mapping[str, Any],
    keys: NotGivenOr[Sequence[str]],
    max: NotGivenOr[int],
    account_id: NotGivenOr[str],
    segment_ids: NotGivenOr[Sequence[str]],
    category_ids: NotGivenOr[Sequence[str]],
    campaign_ids: NotGivenOr[Sequence[str]],
    skip_existing: NotGivenOr[bool],
    find_emails: NotGivenOr[bool],
) -> dict[str, object]:
    return drop_not_given(
        {
            "query": dict(query),
            "keys": _list(keys),
            "max": max,
            "account_id": account_id,
            "segment_ids": _list(segment_ids),
            "category_ids": _list(category_ids),
            "campaign_ids": _list(campaign_ids),
            "skip_existing": skip_existing,
            "find_emails": find_emails,
        }
    )


def _saved_search_body(
    *,
    name: NotGivenOr[str],
    query: NotGivenOr[Mapping[str, Any]],
) -> dict[str, object]:
    return drop_not_given({"name": name, "query": _mapping(query)})


def _reply_body(
    *,
    body: NotGivenOr[str],
    voice: NotGivenOr[Mapping[str, Any]],
) -> dict[str, object]:
    return drop_not_given({"body": body, "voice": _mapping(voice)})


def _conversation_query(
    *,
    account_id: NotGivenOr[str],
    channel: NotGivenOr[str],
    contact_id: NotGivenOr[str],
    unread: NotGivenOr[bool],
    limit: NotGivenOr[int],
    cursor: NotGivenOr[str],
) -> dict[str, object]:
    return {
        "account_id": account_id,
        "channel": channel,
        "contact_id": contact_id,
        "unread": unread,
        "limit": limit,
        "cursor": cursor,
    }


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------


class Social(SyncAPIResource):
    """Synchronous ``social`` resource."""

    # -- status, channels, link ------------------------------------------------

    def status(self, *, options: RequestOptions | None = None) -> SocialStatus:
        """Report whether social accounts are available, the mode and the price.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return self._get("/social/status", cast_to=SocialStatus, options=options)

    def channels(self, *, options: RequestOptions | None = None) -> SocialChannels:
        """List what each channel can do, and its limits.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return self._get("/social/channels", cast_to=SocialChannels, options=options)

    def start_link(self, *, options: RequestOptions | None = None) -> SocialLinkStart:
        """Start linking the workspace's own GraphKit workspace.

        Answers GraphKit's page where the customer approves it. A workspace
        with accounts Warmbly bills answers ``409`` ``social_mode_conflict``.
        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails`` and ``manage_billing``.
        """
        return self._post("/social/link", cast_to=SocialLinkStart, options=options)

    def complete_link(
        self, session_id: str, *, options: RequestOptions | None = None
    ) -> SocialStatus:
        """Read a link session back once approved, and answer the new status.

        Repeating it changes nothing. Requires the ``MANAGE_SOCIAL`` API
        permission and the member's ``manage_emails`` and ``manage_billing``.

        Args:
            session_id: The ``link_session`` GraphKit returned to.
        """
        return self._post(
            f"/social/link/{session_id}/complete",
            cast_to=SocialStatus,
            options=options,
        )

    def unlink(self, *, options: RequestOptions | None = None) -> None:
        """Unlink the GraphKit workspace (``204``).

        Its accounts are removed from Warmbly and stay in GraphKit. Requires
        the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails`` and ``manage_billing``.
        """
        self._delete("/social/link", cast_to=type(None), options=options)

    # -- connections -------------------------------------------------------------

    def connect_quote(
        self,
        *,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialConnectQuote:
        """Price connecting an account now.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.

        Args:
            account_id: Price a reconnect of this account, which is free.
        """
        return self._get(
            "/social/connect-quote",
            cast_to=SocialConnectQuote,
            query={"account_id": account_id},
            options=options,
        )

    def create_connection(
        self,
        *,
        acknowledged: bool,
        channel: NotGivenOr[str] = NOT_GIVEN,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        accept: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialConnectResult:
        """Start connecting (or reconnecting) an account (``201``).

        A new account Warmbly bills charges its first month now, from the
        balance and then the saved card, with the store's payment refusals.
        Without ``accept=True`` a charged connection answers ``409``
        ``social_accept_required`` with ``details.quote``; without a plan it
        answers ``402`` ``social_plan_required``. The idempotency key the SDK
        sends makes a retry return the same session rather than charge twice.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails`` and ``manage_billing``.

        Args:
            acknowledged: Must be ``True``: the caller accepts the terms for
                automating a social account (``400``
                ``social_acknowledgement_required`` otherwise).
            channel: ``linkedin``, ``instagram``, ``whatsapp``, ``telegram`` or
                ``facebook``. Required for a new account.
            account_id: Reconnect this account instead; never charged.
            timezone: The account's IANA time zone.
            accept: Accept the charge :meth:`connect_quote` showed.
        """
        return self._post(
            "/social/connections",
            cast_to=SocialConnectResult,
            body=_connection_body(
                channel=channel,
                account_id=account_id,
                timezone=timezone,
                accept=accept,
                acknowledged=acknowledged,
            ),
            options=options,
        )

    def retrieve_connection(
        self, session_id: str, *, options: RequestOptions | None = None
    ) -> SocialConnectSession:
        """Fetch a connect session; poll it about every 2 seconds while a QR or pairing code shows.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return self._get(
            f"/social/connections/{session_id}",
            cast_to=SocialConnectSession,
            options=options,
        )

    def sign_in(
        self,
        session_id: str,
        *,
        method: str,
        username: NotGivenOr[str] = NOT_GIVEN,
        password: NotGivenOr[str] = NOT_GIVEN,
        cookies: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        phone_number: NotGivenOr[str] = NOT_GIVEN,
        two_factor_password: NotGivenOr[str] = NOT_GIVEN,
        recruiter: NotGivenOr[bool] = NOT_GIVEN,
        country: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialConnectSession:
        """Sign a connect session in.

        Send only the fields *method* uses; any other is refused. The
        credentials go to GraphKit once and are never stored, so the server
        keeps no copy of the request and ignores the idempotency key here.
        For the same reason the SDK does not resend it after a timeout or a
        ``5xx``; read the session with :meth:`retrieve_connection` before
        trying again (or pass ``options={"max_retries": n}`` to opt in). A
        refused sign-in answers ``422`` ``social_sign_in_failed`` (at most 5
        attempts per session), and too many refusals in a day ``429``
        ``social_too_many_sign_ins``.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.

        Args:
            method: ``password`` (with *username* and *password*, and
                *recruiter* on LinkedIn), ``cookie`` (with *cookies*, keyed by
                the channel's cookie names), ``qr`` (nothing else) or
                ``pairing_code`` (with *phone_number*).
        """
        return self._post(
            f"/social/connections/{session_id}/sign-in",
            cast_to=SocialConnectSession,
            body=_sign_in_body(
                method=method,
                username=username,
                password=password,
                cookies=cookies,
                phone_number=phone_number,
                two_factor_password=two_factor_password,
                recruiter=recruiter,
                country=country,
            ),
            options=_send_once(options),
        )

    def answer_checkpoint(
        self,
        session_id: str,
        *,
        code: NotGivenOr[str] = NOT_GIVEN,
        choice: NotGivenOr[str] = NOT_GIVEN,
        choices: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        two_factor_password: NotGivenOr[str] = NOT_GIVEN,
        secret: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialConnectSession:
        """Answer the check a sign-in stopped at.

        Like :meth:`sign_in`, the answer is not stored, the idempotency key
        is ignored, and the SDK does not resend it after a failure. Requires the ``MANAGE_SOCIAL`` API permission and the
        member's ``manage_emails``.

        Args:
            code: The code the network sent.
            choice: One of the checkpoint's ``choices`` by ``id``.
            choices: Several choices, for a checkpoint that takes them.
            two_factor_password: Telegram's cloud password, on a
                ``two_factor`` checkpoint delivered as ``cloud_password``.
            secret: The PIN or recovery code an ``encrypted_history`` choice
                takes.
        """
        return self._post(
            f"/social/connections/{session_id}/answer",
            cast_to=SocialConnectSession,
            body=_answer_body(
                code=code,
                choice=choice,
                choices=choices,
                two_factor_password=two_factor_password,
                secret=secret,
            ),
            options=_send_once(options),
        )

    def choose_method(
        self,
        session_id: str,
        *,
        challenge: str,
        options: RequestOptions | None = None,
    ) -> SocialConnectSession:
        """Pick how the network delivers its check.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return self._post(
            f"/social/connections/{session_id}/method",
            cast_to=SocialConnectSession,
            body={"challenge": challenge},
            options=options,
        )

    def resend_code(
        self, session_id: str, *, options: RequestOptions | None = None
    ) -> SocialConnectSession:
        """Ask the network to send the check's code again (when ``can_resend``).

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return self._post(
            f"/social/connections/{session_id}/resend",
            cast_to=SocialConnectSession,
            options=options,
        )

    def cancel_connection(
        self, session_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Cancel a connect session (``204``); a charge it made is refunded.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        self._delete(
            f"/social/connections/{session_id}", cast_to=type(None), options=options
        )

    # -- accounts ----------------------------------------------------------------

    def list_accounts(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[SocialAccount]:
        """List the workspace's social accounts (auto-paginating).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.

        Args:
            limit: Page size, 1 to 100.
            cursor: An opaque cursor from a previous page.
        """
        return self._get_api_list(
            "/social/accounts",
            model=SocialAccount,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    def retrieve_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Fetch one social account with its limits, usage and billing.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return self._get(
            f"/social/accounts/{account_id}", cast_to=SocialAccount, options=options
        )

    def update_account(
        self,
        account_id: str,
        *,
        limits: NotGivenOr[Mapping[str, int]] = NOT_GIVEN,
        weekly_limits: NotGivenOr[Mapping[str, int]] = NOT_GIVEN,
        working_hours: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        withdraw_invites_after_days: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialAccount:
        """Change an account's limits, hours, time zone, warm-up or invite withdrawal.

        A limit above its ceiling answers ``400`` ``social_invalid_request``
        with ``details.fields``. Requires the ``MANAGE_SOCIAL`` API permission
        and the member's ``manage_emails``.

        Args:
            limits: Daily limits keyed by action type.
            weekly_limits: Weekly limits keyed by action type.
            working_hours: ``{"days": [1, 2, 3, 4, 5], "start": "09:00",
                "end": "17:00"}``.
            timezone: An IANA time zone such as ``Europe/London``.
            warmup: ``{"enabled": True, "weeks": 3, "start_percent": 20}``.
            withdraw_invites_after_days: Withdraw a LinkedIn invite left
                pending this long.
        """
        return self._patch(
            f"/social/accounts/{account_id}",
            cast_to=SocialAccount,
            body=_account_patch_body(
                limits=limits,
                weekly_limits=weekly_limits,
                working_hours=working_hours,
                timezone=timezone,
                warmup=warmup,
                withdraw_invites_after_days=withdraw_invites_after_days,
            ),
            options=options,
        )

    def pause_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Pause an account; its queued steps wait.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return self._post(
            f"/social/accounts/{account_id}/pause",
            cast_to=SocialAccount,
            options=options,
        )

    def resume_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Resume a paused account.

        An account paused because its month went unpaid answers ``402``
        ``social_unpaid``; paying the month resumes it. Requires the
        ``MANAGE_SOCIAL`` API permission and the member's ``manage_emails``.
        """
        return self._post(
            f"/social/accounts/{account_id}/resume",
            cast_to=SocialAccount,
            options=options,
        )

    def resume_invites(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Resume invitations on a LinkedIn account that has them paused.

        Starts a fresh acceptance sample. It cannot lift a pause of the whole
        account; use :meth:`resume_account` for that. Requires the
        ``MANAGE_SOCIAL`` API permission and the member's ``manage_emails``.
        """
        return self._post(
            f"/social/accounts/{account_id}/resume-invites",
            cast_to=SocialAccount,
            options=options,
        )

    def account_capacity(
        self,
        account_id: str,
        *,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialCapacity:
        """See how an account's daily actions are shared between campaigns.

        Requires the ``READ_SOCIAL`` and ``READ_CAMPAIGNS`` API permissions
        and the member's ``manage_emails`` and ``view_campaigns``.

        Args:
            account_id: The social account.
            campaign_id: Preview launching this saved campaign. The live queue
                is left unchanged.
        """
        return self._get(
            f"/social/accounts/{account_id}/capacity",
            cast_to=SocialCapacity,
            query={"campaign_id": campaign_id},
            options=options,
        )

    def resync_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Read the account from the network again.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return self._post(
            f"/social/accounts/{account_id}/resync",
            cast_to=SocialAccount,
            options=options,
        )

    def remove_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove an account (``204``).

        The month in progress is not refunded; a month charged ahead that has
        not started is. Requires the ``MANAGE_SOCIAL`` API permission and the
        member's ``manage_emails`` and ``manage_billing``.
        """
        self._delete(
            f"/social/accounts/{account_id}", cast_to=type(None), options=options
        )

    # -- voice note recordings -----------------------------------------------------

    def upload_audio(
        self,
        *,
        file: bytes,
        duration_seconds: int,
        filename: str = "voice-note.m4a",
        content_type: str = "audio/mp4",
        options: RequestOptions | None = None,
    ) -> SocialAudio:
        """Upload a recording for a voice note step (``201``).

        Use the answer's ``id`` as ``voice.audio_id`` on the step. Requires the
        ``MANAGE_SOCIAL`` API permission and the member's ``manage_campaigns``.

        Args:
            file: The audio, at most 16 MiB.
            duration_seconds: Its length, 1 to 300, no longer than the step's
                channel allows in ``voice_note_max_seconds``.
            filename: The filename to send in the multipart part.
            content_type: The audio's MIME type.
        """
        return self._client.request(
            cast_to=SocialAudio,
            method="POST",
            path="/social/audio",
            files={"file": (filename, file, content_type)},
            form={"duration_seconds": str(duration_seconds)},
            options=options,
        )

    def delete_audio(
        self, audio_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Delete a recording (``204``); refused while a queued step still uses it.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_campaigns``.
        """
        self._delete(f"/social/audio/{audio_id}", cast_to=type(None), options=options)

    # -- lead search ---------------------------------------------------------------

    def search_catalog(
        self, *, options: RequestOptions | None = None
    ) -> SocialSearchCatalog:
        """List the LinkedIn lead search sources, their filters and caps.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return self._get(
            "/social/search/catalog", cast_to=SocialSearchCatalog, options=options
        )

    def search(
        self,
        *,
        query: Mapping[str, Any],
        account_id: NotGivenOr[str] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialSearchPage:
        """Run a LinkedIn lead search and mark each hit with what Warmbly already did.

        One page per call: pass ``next_cursor`` back as *cursor*. A query that
        changed since the cursor was issued answers ``409`` ``stale_cursor``,
        and a workspace with no LinkedIn account and no linked workspace
        ``409`` ``account_unavailable``. Requires the ``READ_SOCIAL`` API
        permission and the member's ``view_contacts``.

        Args:
            query: The search, in the shape :meth:`search_catalog` describes.
            account_id: The LinkedIn account to search from.
            cursor: ``next_cursor`` from the previous page.
            limit: Page size.
        """
        return self._post(
            "/social/search",
            cast_to=SocialSearchPage,
            body=_search_body(
                query=query, account_id=account_id, cursor=cursor, limit=limit
            ),
            options=options,
        )

    def typeahead(
        self,
        *,
        source: str,
        filter: str,
        q: str,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialTypeahead:
        """Suggest values for a search filter.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.

        Args:
            source: The search source from :meth:`search_catalog`.
            filter: The filter to suggest values for.
            q: What was typed.
            account_id: The LinkedIn account to ask through.
        """
        return self._get(
            "/social/search/typeahead",
            cast_to=SocialTypeahead,
            query={
                "source": source,
                "filter": filter,
                "q": q,
                "account_id": account_id,
            },
            options=options,
        )

    def parse_url(
        self, *, url: str, options: RequestOptions | None = None
    ) -> SocialQuery:
        """Turn a LinkedIn search address into a query.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return self._post(
            "/social/search/parse-url",
            cast_to=SocialQuery,
            body={"url": url},
            options=options,
        )

    def build_query(
        self,
        *,
        prompt: str,
        source: NotGivenOr[str] = NOT_GIVEN,
        current_query: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialAIQuery:
        """Have the AI search builder write or change a query from a description.

        Charged to the AI balance at cost (``402`` when it is empty, ``429`` at
        the spend limit); the idempotency key the SDK sends makes a retry
        charged once. Requires the ``READ_SOCIAL`` API permission and the
        member's ``view_contacts``.

        Args:
            prompt: What to search for, in plain words.
            source: The search source to write for.
            current_query: A query to change rather than start from scratch.
        """
        return self._post(
            "/social/search/ai",
            cast_to=SocialAIQuery,
            body=_ai_body(prompt=prompt, source=source, current_query=current_query),
            options=options,
        )

    def import_leads(
        self,
        *,
        query: Mapping[str, Any],
        keys: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        max: NotGivenOr[int] = NOT_GIVEN,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        segment_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        category_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        skip_existing: NotGivenOr[bool] = NOT_GIVEN,
        find_emails: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialImportResult:
        """Add search results to contacts, at most 500 at once.

        With ``find_emails=True`` the import runs in the background
        (``202``) and the answer carries only ``import_id``: each person
        without an address is looked up through the lead finder, charged only
        for an address that verifies. An instance without the lead finder
        answers ``503`` ``linkedin_email_finder_unavailable``.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_contacts``.

        Args:
            query: The search the results came from.
            keys: The hits to import, by ``key``.
            max: Import the first this many results instead of *keys*.
            account_id: The LinkedIn account the search ran from.
            segment_ids: Segments to put the contacts in.
            category_ids: Labels to put on the contacts.
            campaign_ids: Campaigns to add the contacts to.
            skip_existing: Leave people already contacts as they are.
            find_emails: Look up a work email for each person without one.
        """
        return self._post(
            "/social/search/import",
            cast_to=SocialImportResult,
            body=_import_body(
                query=query,
                keys=keys,
                max=max,
                account_id=account_id,
                segment_ids=segment_ids,
                category_ids=category_ids,
                campaign_ids=campaign_ids,
                skip_existing=skip_existing,
                find_emails=find_emails,
            ),
            options=options,
        )

    def retrieve_import(
        self, import_id: str, *, options: RequestOptions | None = None
    ) -> SocialImport:
        """Fetch a background LinkedIn import's progress.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return self._get(
            f"/social/imports/{import_id}", cast_to=SocialImport, options=options
        )

    def contact_activity(
        self, contact_id: str, *, options: RequestOptions | None = None
    ) -> SocialContactActivity:
        """List a contact's social campaign steps and conversations.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return self._get(
            f"/social/contacts/{contact_id}/activity",
            cast_to=SocialContactActivity,
            options=options,
        )

    def retrieve_profile(
        self,
        *,
        recipient: str,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialProfile:
        """Fetch one profile on the account's channel.

        A profile that does not exist answers ``422`` ``recipient_invalid``.
        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.

        Args:
            recipient: The profile address, public id or handle.
            account_id: The account to look through.
        """
        return self._get(
            "/social/profiles",
            cast_to=SocialProfile,
            query={"recipient": recipient, "account_id": account_id},
            options=options,
        )

    # -- saved searches --------------------------------------------------------------

    def list_saved_searches(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[SocialSavedSearch]:
        """List saved LinkedIn searches (auto-paginating).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return self._get_api_list(
            "/social/saved-searches",
            model=SocialSavedSearch,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    def create_saved_search(
        self,
        *,
        name: str,
        query: Mapping[str, Any],
        options: RequestOptions | None = None,
    ) -> SocialSavedSearch:
        """Save a LinkedIn search under a name (``201``).

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return self._post(
            "/social/saved-searches",
            cast_to=SocialSavedSearch,
            body=_saved_search_body(name=name, query=query),
            options=options,
        )

    def update_saved_search(
        self,
        saved_search_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        query: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialSavedSearch:
        """Rename a saved search or replace its query.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return self._patch(
            f"/social/saved-searches/{saved_search_id}",
            cast_to=SocialSavedSearch,
            body=_saved_search_body(name=name, query=query),
            options=options,
        )

    def delete_saved_search(
        self, saved_search_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Delete a saved search (``204``).

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        self._delete(
            f"/social/saved-searches/{saved_search_id}",
            cast_to=type(None),
            options=options,
        )

    # -- conversations -----------------------------------------------------------------

    def list_conversations(
        self,
        *,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        channel: NotGivenOr[str] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        unread: NotGivenOr[bool] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[SocialConversation]:
        """List social conversations (auto-paginating).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``access_unibox``.

        Args:
            account_id: Only this account's conversations.
            channel: Only this channel's; an unknown one answers ``400``
                ``invalid_channel``.
            contact_id: Only conversations with this contact.
            unread: Only conversations with unread messages.
        """
        return self._get_api_list(
            "/social/conversations",
            model=SocialConversation,
            query=_conversation_query(
                account_id=account_id,
                channel=channel,
                contact_id=contact_id,
                unread=unread,
                limit=limit,
                cursor=cursor,
            ),
            options=options,
        )

    def retrieve_conversation(
        self, conversation_id: str, *, options: RequestOptions | None = None
    ) -> SocialConversation:
        """Fetch one conversation.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``access_unibox``.
        """
        return self._get(
            f"/social/conversations/{conversation_id}",
            cast_to=SocialConversation,
            options=options,
        )

    def list_messages(
        self,
        conversation_id: str,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[SocialMessage]:
        """List a conversation's messages (auto-paginating).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``access_unibox``.
        """
        return self._get_api_list(
            f"/social/conversations/{conversation_id}/messages",
            model=SocialMessage,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    def send_message(
        self,
        conversation_id: str,
        *,
        body: NotGivenOr[str] = NOT_GIVEN,
        voice: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialMessage:
        """Reply in a conversation from its account (``201``).

        A WhatsApp, Telegram or Facebook message to a contact without a
        consent basis on that channel answers ``422`` ``consent_required``.
        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``access_unibox``.

        Args:
            body: The text, 1 character up to the channel's
                ``message_max_chars``.
            voice: A voice note instead: ``{"mode": "recording", "audio_id":
                ...}`` or ``{"mode": "written", "script": ...}``.
        """
        return self._post(
            f"/social/conversations/{conversation_id}/messages",
            cast_to=SocialMessage,
            body=_reply_body(body=body, voice=voice),
            options=options,
        )

    def mark_read(
        self, conversation_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Mark a conversation read (``204``).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``access_unibox``.
        """
        self._post(
            f"/social/conversations/{conversation_id}/read",
            cast_to=type(None),
            options=options,
        )


class AsyncSocial(AsyncAPIResource):
    """Asynchronous ``social`` resource."""

    # -- status, channels, link ------------------------------------------------

    async def status(self, *, options: RequestOptions | None = None) -> SocialStatus:
        """Report whether social accounts are available, the mode and the price.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return await self._get("/social/status", cast_to=SocialStatus, options=options)

    async def channels(
        self, *, options: RequestOptions | None = None
    ) -> SocialChannels:
        """List what each channel can do, and its limits.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return await self._get(
            "/social/channels", cast_to=SocialChannels, options=options
        )

    async def start_link(
        self, *, options: RequestOptions | None = None
    ) -> SocialLinkStart:
        """Start linking the workspace's own GraphKit workspace.

        Answers GraphKit's page where the customer approves it. A workspace
        with accounts Warmbly bills answers ``409`` ``social_mode_conflict``.
        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails`` and ``manage_billing``.
        """
        return await self._post(
            "/social/link", cast_to=SocialLinkStart, options=options
        )

    async def complete_link(
        self, session_id: str, *, options: RequestOptions | None = None
    ) -> SocialStatus:
        """Read a link session back once approved, and answer the new status.

        Repeating it changes nothing. Requires the ``MANAGE_SOCIAL`` API
        permission and the member's ``manage_emails`` and ``manage_billing``.

        Args:
            session_id: The ``link_session`` GraphKit returned to.
        """
        return await self._post(
            f"/social/link/{session_id}/complete",
            cast_to=SocialStatus,
            options=options,
        )

    async def unlink(self, *, options: RequestOptions | None = None) -> None:
        """Unlink the GraphKit workspace (``204``).

        Its accounts are removed from Warmbly and stay in GraphKit. Requires
        the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails`` and ``manage_billing``.
        """
        await self._delete("/social/link", cast_to=type(None), options=options)

    # -- connections -------------------------------------------------------------

    async def connect_quote(
        self,
        *,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialConnectQuote:
        """Price connecting an account now.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.

        Args:
            account_id: Price a reconnect of this account, which is free.
        """
        return await self._get(
            "/social/connect-quote",
            cast_to=SocialConnectQuote,
            query={"account_id": account_id},
            options=options,
        )

    async def create_connection(
        self,
        *,
        acknowledged: bool,
        channel: NotGivenOr[str] = NOT_GIVEN,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        accept: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialConnectResult:
        """Start connecting (or reconnecting) an account (``201``).

        A new account Warmbly bills charges its first month now, from the
        balance and then the saved card, with the store's payment refusals.
        Without ``accept=True`` a charged connection answers ``409``
        ``social_accept_required`` with ``details.quote``; without a plan it
        answers ``402`` ``social_plan_required``. The idempotency key the SDK
        sends makes a retry return the same session rather than charge twice.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails`` and ``manage_billing``.

        Args:
            acknowledged: Must be ``True``: the caller accepts the terms for
                automating a social account (``400``
                ``social_acknowledgement_required`` otherwise).
            channel: ``linkedin``, ``instagram``, ``whatsapp``, ``telegram`` or
                ``facebook``. Required for a new account.
            account_id: Reconnect this account instead; never charged.
            timezone: The account's IANA time zone.
            accept: Accept the charge :meth:`connect_quote` showed.
        """
        return await self._post(
            "/social/connections",
            cast_to=SocialConnectResult,
            body=_connection_body(
                channel=channel,
                account_id=account_id,
                timezone=timezone,
                accept=accept,
                acknowledged=acknowledged,
            ),
            options=options,
        )

    async def retrieve_connection(
        self, session_id: str, *, options: RequestOptions | None = None
    ) -> SocialConnectSession:
        """Fetch a connect session; poll it about every 2 seconds while a QR or pairing code shows.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return await self._get(
            f"/social/connections/{session_id}",
            cast_to=SocialConnectSession,
            options=options,
        )

    async def sign_in(
        self,
        session_id: str,
        *,
        method: str,
        username: NotGivenOr[str] = NOT_GIVEN,
        password: NotGivenOr[str] = NOT_GIVEN,
        cookies: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        phone_number: NotGivenOr[str] = NOT_GIVEN,
        two_factor_password: NotGivenOr[str] = NOT_GIVEN,
        recruiter: NotGivenOr[bool] = NOT_GIVEN,
        country: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialConnectSession:
        """Sign a connect session in.

        Send only the fields *method* uses; any other is refused. The
        credentials go to GraphKit once and are never stored, so the server
        keeps no copy of the request and ignores the idempotency key here.
        For the same reason the SDK does not resend it after a timeout or a
        ``5xx``; read the session with :meth:`retrieve_connection` before
        trying again (or pass ``options={"max_retries": n}`` to opt in). A
        refused sign-in answers ``422`` ``social_sign_in_failed`` (at most 5
        attempts per session), and too many refusals in a day ``429``
        ``social_too_many_sign_ins``.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.

        Args:
            method: ``password`` (with *username* and *password*, and
                *recruiter* on LinkedIn), ``cookie`` (with *cookies*, keyed by
                the channel's cookie names), ``qr`` (nothing else) or
                ``pairing_code`` (with *phone_number*).
        """
        return await self._post(
            f"/social/connections/{session_id}/sign-in",
            cast_to=SocialConnectSession,
            body=_sign_in_body(
                method=method,
                username=username,
                password=password,
                cookies=cookies,
                phone_number=phone_number,
                two_factor_password=two_factor_password,
                recruiter=recruiter,
                country=country,
            ),
            options=_send_once(options),
        )

    async def answer_checkpoint(
        self,
        session_id: str,
        *,
        code: NotGivenOr[str] = NOT_GIVEN,
        choice: NotGivenOr[str] = NOT_GIVEN,
        choices: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        two_factor_password: NotGivenOr[str] = NOT_GIVEN,
        secret: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialConnectSession:
        """Answer the check a sign-in stopped at.

        Like :meth:`sign_in`, the answer is not stored, the idempotency key
        is ignored, and the SDK does not resend it after a failure. Requires the ``MANAGE_SOCIAL`` API permission and the
        member's ``manage_emails``.

        Args:
            code: The code the network sent.
            choice: One of the checkpoint's ``choices`` by ``id``.
            choices: Several choices, for a checkpoint that takes them.
            two_factor_password: Telegram's cloud password, on a
                ``two_factor`` checkpoint delivered as ``cloud_password``.
            secret: The PIN or recovery code an ``encrypted_history`` choice
                takes.
        """
        return await self._post(
            f"/social/connections/{session_id}/answer",
            cast_to=SocialConnectSession,
            body=_answer_body(
                code=code,
                choice=choice,
                choices=choices,
                two_factor_password=two_factor_password,
                secret=secret,
            ),
            options=_send_once(options),
        )

    async def choose_method(
        self,
        session_id: str,
        *,
        challenge: str,
        options: RequestOptions | None = None,
    ) -> SocialConnectSession:
        """Pick how the network delivers its check.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return await self._post(
            f"/social/connections/{session_id}/method",
            cast_to=SocialConnectSession,
            body={"challenge": challenge},
            options=options,
        )

    async def resend_code(
        self, session_id: str, *, options: RequestOptions | None = None
    ) -> SocialConnectSession:
        """Ask the network to send the check's code again (when ``can_resend``).

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return await self._post(
            f"/social/connections/{session_id}/resend",
            cast_to=SocialConnectSession,
            options=options,
        )

    async def cancel_connection(
        self, session_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Cancel a connect session (``204``); a charge it made is refunded.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        await self._delete(
            f"/social/connections/{session_id}", cast_to=type(None), options=options
        )

    # -- accounts ----------------------------------------------------------------

    def list_accounts(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[SocialAccount]:
        """List the workspace's social accounts (auto-paginating).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.

        Args:
            limit: Page size, 1 to 100.
            cursor: An opaque cursor from a previous page.
        """
        return self._get_api_list(
            "/social/accounts",
            model=SocialAccount,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    async def retrieve_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Fetch one social account with its limits, usage and billing.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return await self._get(
            f"/social/accounts/{account_id}", cast_to=SocialAccount, options=options
        )

    async def update_account(
        self,
        account_id: str,
        *,
        limits: NotGivenOr[Mapping[str, int]] = NOT_GIVEN,
        weekly_limits: NotGivenOr[Mapping[str, int]] = NOT_GIVEN,
        working_hours: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        withdraw_invites_after_days: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialAccount:
        """Change an account's limits, hours, time zone, warm-up or invite withdrawal.

        A limit above its ceiling answers ``400`` ``social_invalid_request``
        with ``details.fields``. Requires the ``MANAGE_SOCIAL`` API permission
        and the member's ``manage_emails``.

        Args:
            limits: Daily limits keyed by action type.
            weekly_limits: Weekly limits keyed by action type.
            working_hours: ``{"days": [1, 2, 3, 4, 5], "start": "09:00",
                "end": "17:00"}``.
            timezone: An IANA time zone such as ``Europe/London``.
            warmup: ``{"enabled": True, "weeks": 3, "start_percent": 20}``.
            withdraw_invites_after_days: Withdraw a LinkedIn invite left
                pending this long.
        """
        return await self._patch(
            f"/social/accounts/{account_id}",
            cast_to=SocialAccount,
            body=_account_patch_body(
                limits=limits,
                weekly_limits=weekly_limits,
                working_hours=working_hours,
                timezone=timezone,
                warmup=warmup,
                withdraw_invites_after_days=withdraw_invites_after_days,
            ),
            options=options,
        )

    async def pause_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Pause an account; its queued steps wait.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return await self._post(
            f"/social/accounts/{account_id}/pause",
            cast_to=SocialAccount,
            options=options,
        )

    async def resume_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Resume a paused account.

        An account paused because its month went unpaid answers ``402``
        ``social_unpaid``; paying the month resumes it. Requires the
        ``MANAGE_SOCIAL`` API permission and the member's ``manage_emails``.
        """
        return await self._post(
            f"/social/accounts/{account_id}/resume",
            cast_to=SocialAccount,
            options=options,
        )

    async def resume_invites(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Resume invitations on a LinkedIn account that has them paused.

        Starts a fresh acceptance sample. It cannot lift a pause of the whole
        account; use :meth:`resume_account` for that. Requires the
        ``MANAGE_SOCIAL`` API permission and the member's ``manage_emails``.
        """
        return await self._post(
            f"/social/accounts/{account_id}/resume-invites",
            cast_to=SocialAccount,
            options=options,
        )

    async def account_capacity(
        self,
        account_id: str,
        *,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialCapacity:
        """See how an account's daily actions are shared between campaigns.

        Requires the ``READ_SOCIAL`` and ``READ_CAMPAIGNS`` API permissions
        and the member's ``manage_emails`` and ``view_campaigns``.

        Args:
            account_id: The social account.
            campaign_id: Preview launching this saved campaign. The live queue
                is left unchanged.
        """
        return await self._get(
            f"/social/accounts/{account_id}/capacity",
            cast_to=SocialCapacity,
            query={"campaign_id": campaign_id},
            options=options,
        )

    async def resync_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> SocialAccount:
        """Read the account from the network again.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_emails``.
        """
        return await self._post(
            f"/social/accounts/{account_id}/resync",
            cast_to=SocialAccount,
            options=options,
        )

    async def remove_account(
        self, account_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove an account (``204``).

        The month in progress is not refunded; a month charged ahead that has
        not started is. Requires the ``MANAGE_SOCIAL`` API permission and the
        member's ``manage_emails`` and ``manage_billing``.
        """
        await self._delete(
            f"/social/accounts/{account_id}", cast_to=type(None), options=options
        )

    # -- voice note recordings -----------------------------------------------------

    async def upload_audio(
        self,
        *,
        file: bytes,
        duration_seconds: int,
        filename: str = "voice-note.m4a",
        content_type: str = "audio/mp4",
        options: RequestOptions | None = None,
    ) -> SocialAudio:
        """Upload a recording for a voice note step (``201``).

        Use the answer's ``id`` as ``voice.audio_id`` on the step. Requires the
        ``MANAGE_SOCIAL`` API permission and the member's ``manage_campaigns``.

        Args:
            file: The audio, at most 16 MiB.
            duration_seconds: Its length, 1 to 300, no longer than the step's
                channel allows in ``voice_note_max_seconds``.
            filename: The filename to send in the multipart part.
            content_type: The audio's MIME type.
        """
        return await self._client.request(
            cast_to=SocialAudio,
            method="POST",
            path="/social/audio",
            files={"file": (filename, file, content_type)},
            form={"duration_seconds": str(duration_seconds)},
            options=options,
        )

    async def delete_audio(
        self, audio_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Delete a recording (``204``); refused while a queued step still uses it.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_campaigns``.
        """
        await self._delete(
            f"/social/audio/{audio_id}", cast_to=type(None), options=options
        )

    # -- lead search ---------------------------------------------------------------

    async def search_catalog(
        self, *, options: RequestOptions | None = None
    ) -> SocialSearchCatalog:
        """List the LinkedIn lead search sources, their filters and caps.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return await self._get(
            "/social/search/catalog", cast_to=SocialSearchCatalog, options=options
        )

    async def search(
        self,
        *,
        query: Mapping[str, Any],
        account_id: NotGivenOr[str] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialSearchPage:
        """Run a LinkedIn lead search and mark each hit with what Warmbly already did.

        One page per call: pass ``next_cursor`` back as *cursor*. A query that
        changed since the cursor was issued answers ``409`` ``stale_cursor``,
        and a workspace with no LinkedIn account and no linked workspace
        ``409`` ``account_unavailable``. Requires the ``READ_SOCIAL`` API
        permission and the member's ``view_contacts``.

        Args:
            query: The search, in the shape :meth:`search_catalog` describes.
            account_id: The LinkedIn account to search from.
            cursor: ``next_cursor`` from the previous page.
            limit: Page size.
        """
        return await self._post(
            "/social/search",
            cast_to=SocialSearchPage,
            body=_search_body(
                query=query, account_id=account_id, cursor=cursor, limit=limit
            ),
            options=options,
        )

    async def typeahead(
        self,
        *,
        source: str,
        filter: str,
        q: str,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialTypeahead:
        """Suggest values for a search filter.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.

        Args:
            source: The search source from :meth:`search_catalog`.
            filter: The filter to suggest values for.
            q: What was typed.
            account_id: The LinkedIn account to ask through.
        """
        return await self._get(
            "/social/search/typeahead",
            cast_to=SocialTypeahead,
            query={
                "source": source,
                "filter": filter,
                "q": q,
                "account_id": account_id,
            },
            options=options,
        )

    async def parse_url(
        self, *, url: str, options: RequestOptions | None = None
    ) -> SocialQuery:
        """Turn a LinkedIn search address into a query.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return await self._post(
            "/social/search/parse-url",
            cast_to=SocialQuery,
            body={"url": url},
            options=options,
        )

    async def build_query(
        self,
        *,
        prompt: str,
        source: NotGivenOr[str] = NOT_GIVEN,
        current_query: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialAIQuery:
        """Have the AI search builder write or change a query from a description.

        Charged to the AI balance at cost (``402`` when it is empty, ``429`` at
        the spend limit); the idempotency key the SDK sends makes a retry
        charged once. Requires the ``READ_SOCIAL`` API permission and the
        member's ``view_contacts``.

        Args:
            prompt: What to search for, in plain words.
            source: The search source to write for.
            current_query: A query to change rather than start from scratch.
        """
        return await self._post(
            "/social/search/ai",
            cast_to=SocialAIQuery,
            body=_ai_body(prompt=prompt, source=source, current_query=current_query),
            options=options,
        )

    async def import_leads(
        self,
        *,
        query: Mapping[str, Any],
        keys: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        max: NotGivenOr[int] = NOT_GIVEN,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        segment_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        category_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        skip_existing: NotGivenOr[bool] = NOT_GIVEN,
        find_emails: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialImportResult:
        """Add search results to contacts, at most 500 at once.

        With ``find_emails=True`` the import runs in the background
        (``202``) and the answer carries only ``import_id``: each person
        without an address is looked up through the lead finder, charged only
        for an address that verifies. An instance without the lead finder
        answers ``503`` ``linkedin_email_finder_unavailable``.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``manage_contacts``.

        Args:
            query: The search the results came from.
            keys: The hits to import, by ``key``.
            max: Import the first this many results instead of *keys*.
            account_id: The LinkedIn account the search ran from.
            segment_ids: Segments to put the contacts in.
            category_ids: Labels to put on the contacts.
            campaign_ids: Campaigns to add the contacts to.
            skip_existing: Leave people already contacts as they are.
            find_emails: Look up a work email for each person without one.
        """
        return await self._post(
            "/social/search/import",
            cast_to=SocialImportResult,
            body=_import_body(
                query=query,
                keys=keys,
                max=max,
                account_id=account_id,
                segment_ids=segment_ids,
                category_ids=category_ids,
                campaign_ids=campaign_ids,
                skip_existing=skip_existing,
                find_emails=find_emails,
            ),
            options=options,
        )

    async def retrieve_import(
        self, import_id: str, *, options: RequestOptions | None = None
    ) -> SocialImport:
        """Fetch a background LinkedIn import's progress.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return await self._get(
            f"/social/imports/{import_id}", cast_to=SocialImport, options=options
        )

    async def contact_activity(
        self, contact_id: str, *, options: RequestOptions | None = None
    ) -> SocialContactActivity:
        """List a contact's social campaign steps and conversations.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return await self._get(
            f"/social/contacts/{contact_id}/activity",
            cast_to=SocialContactActivity,
            options=options,
        )

    async def retrieve_profile(
        self,
        *,
        recipient: str,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialProfile:
        """Fetch one profile on the account's channel.

        A profile that does not exist answers ``422`` ``recipient_invalid``.
        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.

        Args:
            recipient: The profile address, public id or handle.
            account_id: The account to look through.
        """
        return await self._get(
            "/social/profiles",
            cast_to=SocialProfile,
            query={"recipient": recipient, "account_id": account_id},
            options=options,
        )

    # -- saved searches --------------------------------------------------------------

    def list_saved_searches(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[SocialSavedSearch]:
        """List saved LinkedIn searches (auto-paginating).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return self._get_api_list(
            "/social/saved-searches",
            model=SocialSavedSearch,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    async def create_saved_search(
        self,
        *,
        name: str,
        query: Mapping[str, Any],
        options: RequestOptions | None = None,
    ) -> SocialSavedSearch:
        """Save a LinkedIn search under a name (``201``).

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return await self._post(
            "/social/saved-searches",
            cast_to=SocialSavedSearch,
            body=_saved_search_body(name=name, query=query),
            options=options,
        )

    async def update_saved_search(
        self,
        saved_search_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        query: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialSavedSearch:
        """Rename a saved search or replace its query.

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        return await self._patch(
            f"/social/saved-searches/{saved_search_id}",
            cast_to=SocialSavedSearch,
            body=_saved_search_body(name=name, query=query),
            options=options,
        )

    async def delete_saved_search(
        self, saved_search_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Delete a saved search (``204``).

        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``view_contacts``.
        """
        await self._delete(
            f"/social/saved-searches/{saved_search_id}",
            cast_to=type(None),
            options=options,
        )

    # -- conversations -----------------------------------------------------------------

    def list_conversations(
        self,
        *,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        channel: NotGivenOr[str] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        unread: NotGivenOr[bool] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[SocialConversation]:
        """List social conversations (auto-paginating).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``access_unibox``.

        Args:
            account_id: Only this account's conversations.
            channel: Only this channel's; an unknown one answers ``400``
                ``invalid_channel``.
            contact_id: Only conversations with this contact.
            unread: Only conversations with unread messages.
        """
        return self._get_api_list(
            "/social/conversations",
            model=SocialConversation,
            query=_conversation_query(
                account_id=account_id,
                channel=channel,
                contact_id=contact_id,
                unread=unread,
                limit=limit,
                cursor=cursor,
            ),
            options=options,
        )

    async def retrieve_conversation(
        self, conversation_id: str, *, options: RequestOptions | None = None
    ) -> SocialConversation:
        """Fetch one conversation.

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``access_unibox``.
        """
        return await self._get(
            f"/social/conversations/{conversation_id}",
            cast_to=SocialConversation,
            options=options,
        )

    def list_messages(
        self,
        conversation_id: str,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[SocialMessage]:
        """List a conversation's messages (auto-paginating).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``access_unibox``.
        """
        return self._get_api_list(
            f"/social/conversations/{conversation_id}/messages",
            model=SocialMessage,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    async def send_message(
        self,
        conversation_id: str,
        *,
        body: NotGivenOr[str] = NOT_GIVEN,
        voice: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SocialMessage:
        """Reply in a conversation from its account (``201``).

        A WhatsApp, Telegram or Facebook message to a contact without a
        consent basis on that channel answers ``422`` ``consent_required``.
        Requires the ``MANAGE_SOCIAL`` API permission and the member's
        ``access_unibox``.

        Args:
            body: The text, 1 character up to the channel's
                ``message_max_chars``.
            voice: A voice note instead: ``{"mode": "recording", "audio_id":
                ...}`` or ``{"mode": "written", "script": ...}``.
        """
        return await self._post(
            f"/social/conversations/{conversation_id}/messages",
            cast_to=SocialMessage,
            body=_reply_body(body=body, voice=voice),
            options=options,
        )

    async def mark_read(
        self, conversation_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Mark a conversation read (``204``).

        Requires the ``READ_SOCIAL`` API permission and the member's
        ``access_unibox``.
        """
        await self._post(
            f"/social/conversations/{conversation_id}/read",
            cast_to=type(None),
            options=options,
        )
