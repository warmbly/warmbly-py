"""The ``emails`` resource: manage email accounts (mailboxes).

Maps to the ``/v1/emails`` route group. An :class:`EmailAccount` is a connected
mailbox (Gmail, Outlook, or SMTP/IMAP) that campaigns send from and that the
warmup engine drives. This resource covers account settings, tracking-domain
configuration, warmup control (start/pause/resume/stop, ban status, appeals),
deliverability auth checks, address verification, bulk tagging, and sending a
one-off email from an account.

Connecting a *new* mailbox through the dashboard's onboarding flow
(``/v1/emails/onboarding/*``) is session-only and absent here. Any workspace
can instead connect mailboxes with the connect API
(:meth:`Emails.connect_smtp_imap`, :meth:`Emails.connect_oauth` and sign-in
links), which needs the ``CONNECT_EMAILS`` permission; registering the
workspace's own Google or Microsoft OAuth clients stays on the Partnership
plan. Client connect links let a client connect mailboxes without an account.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any, cast

from pydantic import Field

from .._models import BaseModel
from .._pagination import AsyncPaginator, SyncCursorPage
from .._resource import AsyncAPIResource, SyncAPIResource
from .._types import NOT_GIVEN, NotGivenOr, RequestOptions, is_given
from .._utils import drop_not_given

__all__ = [
    "AsyncEmails",
    "BulkMailboxResponse",
    "BulkMailboxResult",
    "BulkTagResult",
    "ClientConnectLink",
    "ClientConnectLinkCreated",
    "ClientConnectLinkUse",
    "ClientConnectLinkUses",
    "DNSRecord",
    "DomainRedirect",
    "DomainSetupRedirect",
    "DomainSetupResult",
    "DomainSetupResults",
    "DomainSetupTracking",
    "DomainTrackingResult",
    "EmailAccount",
    "EmailAccountDeleted",
    "EmailAuthCheck",
    "EmailDirectTracking",
    "EmailSendResult",
    "EmailVerification",
    "Emails",
    "GoogleGrantStart",
    "GrantDirectoryUser",
    "GraphKitConnection",
    "GraphKitPreparedLink",
    "MailCertificate",
    "MailboxAllowance",
    "MailboxCertificates",
    "MailboxConnectBulkResult",
    "MailboxConnectLink",
    "MailboxConnectRow",
    "MailboxConnectSummary",
    "MailboxConnectWarmup",
    "MailboxConnected",
    "MailboxGrant",
    "MailboxGrantConfig",
    "MailboxImport",
    "MailboxImportCause",
    "MailboxImportColumn",
    "MailboxImportCounts",
    "MailboxImportDomain",
    "MailboxImportDomainAuth",
    "MailboxImportEndpoint",
    "MailboxImportIssue",
    "MailboxImportPreview",
    "MailboxImportPreviewRow",
    "MailboxImportRow",
    "MailboxImportSummary",
    "MailboxImportVendor",
    "MailboxOAuthApp",
    "MailboxOAuthApps",
    "MailboxServerCertificate",
    "MailboxSignin",
    "MailboxSigninGoogle",
    "MailboxSigninGrant",
    "MailboxSigninOptions",
    "MailboxSigninSwitch",
    "MailboxSigninVendor",
    "MailboxSync",
    "MailboxSyncFolder",
    "MailboxSyncPolicy",
    "MailboxSyncSettings",
    "MailboxSyncState",
    "MailboxVendor",
    "MailboxVendorField",
    "MicrosoftConsentLink",
    "PartnerMailboxEnablement",
    "PremiumPoolPreference",
    "RedirectReach",
    "RedirectWebsite",
    "SendAsIdentity",
    "SendIdentity",
    "SendLifecycleState",
    "SendPauseInfo",
    "SendPauseRelease",
    "SendingBehavior",
    "SendingBehaviorPlan",
    "SendingDomain",
    "SigninMigration",
    "SigninMigrationMailbox",
    "SigninMigrations",
    "TrackingDomainStatus",
    "TrackingDomainUse",
    "TrackingSuggestion",
    "VendorConnection",
    "VendorDomainLink",
    "VendorMailbox",
    "VendorMailboxPage",
    "VendorReconnect",
    "VendorReconnectMailbox",
    "WarmupAppeal",
    "WarmupBanStatus",
    "WarmupFilterTag",
]


class EmailAccount(BaseModel):
    """A connected email account (mailbox).

    ``warmup`` is the timestamp warmup was started at, or ``None`` when warmup
    is off — not a boolean.

    ``provider`` is ``gmail``, ``outlook`` or ``smtp_imap``; ``mail_host``
    names who hosts the mailbox (``google_workspace``, ``microsoft365``, ...)
    and ``auth_method`` how it signs in (``password``, ``app_password``,
    ``oauth`` or ``delegated``), both empty until known. ``send_as_email`` is
    the verified provider alias the mailbox sends from, empty for its own
    address. ``test_mode`` is ``legacy``, ``diagnostic`` or ``off``.
    ``warmup_placement`` is ``folder``, ``inbox`` or ``archive``; a
    ``warmup_retention_days`` of ``0`` means the instance setting. When
    ``relay_folder_moves`` is on, filing a conversation in the unibox moves it
    in the mailbox too. ``external_warmup`` is the owner saying another
    service warms the mailbox (only the Advisor reads it). ``track_direct_mail`` opts hand-written unibox sends
    into open and click tracking. ``warmup_volume_mode`` is ``auto`` (the
    recommended ramp, yielding send slots to a live campaign) or ``manual``
    (the mailbox's own ramp numbers). ``warmup_pool_type`` is the stored pool
    type, where ``premium`` is the Regular pool every paid plan includes;
    ``warmup_tier`` names the pool the mailbox warms in now: ``free``,
    ``regular`` or ``premium`` (the Premium pool, when it holds a slot).
    ``premium_pool_preference`` is ``auto``, ``prefer`` or ``never``, and
    ``premium_pool_admitted_at`` is when the mailbox took its Premium pool
    slot, ``None`` when it holds none. ``purchased`` marks a mailbox bought in the
    store (see :attr:`Warmbly.store`), which cannot be removed or signed in
    again while it is paid for; ``purchase_cancelled_at`` is when its
    subscription ended.
    """

    id: str
    user_id: str | None = None
    organization_id: str | None = None
    worker_id: str | None = None
    email: str | None = None
    name: str | None = None
    provider: str | None = None
    status: str | None = None
    signature_plain: str | None = None
    signature_html: str | None = None
    signature_sync: bool | None = None
    signature_code: bool | None = None
    send_as_email: str | None = None
    mail_host: str | None = None
    auth_method: str | None = None
    domain_grant_id: str | None = None
    vendor_connection_id: str | None = None
    vendor: str | None = None
    purchased: bool | None = None
    purchase_cancelled_at: str | None = None
    avatar_url: str | None = None
    last_id: int | None = None
    campaign_limit: int | None = None
    test_mode: str | None = None
    test_send_enabled: bool | None = None
    test_receive_enabled: bool | None = None
    shared_daily_limit: int | None = None
    rolling_recipient_limit: int | None = None
    min_wait_time: int | None = None
    reply_to: str | None = None
    tracking_domain: str | None = None
    tracking_domain_verified: bool | None = None
    tracking_domain_verified_at: str | None = None
    track_direct_mail: bool | None = None
    auth_state: str | None = None
    auth_spf: bool | None = None
    auth_dkim: bool | None = None
    auth_dmarc: bool | None = None
    auth_dmarc_policy: str | None = None
    auth_reason: str | None = None
    auth_checked_at: str | None = None
    auth_failing_since: str | None = None
    save_to_sent: bool | None = None
    warmup: str | None = None
    warmup_paused_at: str | None = None
    warmup_base: int | None = None
    warmup_max: int | None = None
    warmup_increase: int | None = None
    warmup_reply_rate: int | None = None
    warmup_tag: str | None = None
    warmup_pool_type: str | None = None
    warmup_tier: str | None = None
    premium_pool_preference: str | None = None
    premium_pool_admitted_at: str | None = None
    warmup_start_time: str | None = None
    warmup_end_time: str | None = None
    warmup_days: int | None = None
    warmup_volume_mode: str | None = None
    warmup_placement: str | None = None
    warmup_folder: str | None = None
    warmup_retention_days: int | None = None
    timezone: str | None = None
    relay_folder_moves: bool | None = None
    external_warmup: bool | None = None
    tags: Sequence[str] = []
    last_synced_at: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class EmailAccountDeleted(BaseModel):
    """The result of deleting an email account (``204 No Content``)."""

    id: str | None = None
    deleted: bool | None = None


class TrackingDomainStatus(BaseModel):
    """The tracking-domain configuration and verification state.

    ``cname_target`` is the host this install expects the CNAME to point at.
    ``status`` is stable and machine-readable — ``verified``, ``unset``,
    ``no_target``, ``not_found``, ``wrong_target``, ``proof_missing``,
    ``lookup_error``, or ``pending`` when the value is stored state rather than a fresh lookup —
    and ``observed`` is what DNS actually returned, so a customer can spot
    their own typo. ``txt_name`` and ``txt_value`` are the ownership record a
    new verification needs beside the CNAME. ``tracking_host_unresolvable`` means the record is right
    but this install's own tracking host does not resolve, which is an
    operator problem rather than a customer one.
    """

    tracking_domain: str | None = None
    tracking_domain_verified: bool | None = None
    tracking_domain_verified_at: str | None = None
    cname_target: str | None = None
    txt_name: str | None = None
    txt_value: str | None = None
    status: str | None = None
    message: str | None = None
    observed: str | None = None
    tracking_host_unresolvable: bool | None = None


class EmailAuthCheck(BaseModel):
    """The result of a deliverability authentication check for an account."""

    auth_state: str | None = None
    spf: bool | None = None
    dkim: bool | None = None
    dmarc: bool | None = None
    dmarc_policy: str | None = None
    reason: str | None = None
    checked_at: str | None = None


class EmailVerification(BaseModel):
    """The result of verifying an email address (syntax, MX, SMTP probe)."""

    email: str | None = None
    valid: bool | None = None
    deliverable: bool | None = None
    catch_all: bool | None = None
    reason: str | None = None
    status: str | None = None


class WarmupBanStatus(BaseModel):
    """Whether the warmup pool has blocked an account, and why.

    ``blocked_until`` is when the block lapses on its own, and
    ``pending_appeal`` is ``True`` while an appeal is awaiting review — in
    which case a second :meth:`Emails.warmup_appeal` is refused.
    """

    email_account_id: str | None = None
    blocked: bool | None = None
    health_state: str | None = None
    reason: str | None = None
    blocked_at: str | None = None
    blocked_until: str | None = None
    can_appeal: bool | None = None
    pending_appeal: bool | None = None


class WarmupAppeal(BaseModel):
    """The result of submitting a warmup ban appeal."""

    appeal_id: str | None = None


class BulkTagResult(BaseModel):
    """The result of a bulk tag add/remove."""

    updated: int | None = None


class EmailSendResult(BaseModel):
    """The result of queueing a one-off send from an account.

    Sends are queued as tasks, so ``task_id`` identifies the queued work and
    ``scheduled_at`` is when it fires.
    """

    task_id: str | None = None
    scheduled_at: str | None = None
    send_mode: str | None = None


class MailboxAllowance(BaseModel):
    """How many mailboxes the workspace may hold, and why.

    ``allowance`` and ``remaining`` are ``None`` when the workspace is
    unlimited. ``basis`` explains the number: ``unlimited``, ``free`` (an
    unsubscribed workspace), ``override`` (an operator-approved increase),
    ``plan`` (the plan carries an explicit mailbox column), or ``fair_use``
    (the plan's daily sends divided by ``sends_per_mailbox``).
    """

    used: int | None = None
    allowance: int | None = None
    remaining: int | None = None
    basis: str | None = None
    sends_per_mailbox: int | None = None
    plan_daily_sends: int | None = None
    plan_name: str | None = None
    paid: bool | None = None
    pending_request: dict[str, Any] | None = None


class SendLifecycleState(BaseModel):
    """Whether a mailbox is offered to cold sending.

    ``state`` is ``active`` (in rotation), ``resting`` (pulled out to recover
    on warmup traffic alone, and returning on its own once it has), or
    ``reserve`` (held back by its owner, and never entered or left
    automatically). ``advisor_cap`` is a temporary daily campaign maximum the
    Advisor set (``0`` pauses campaigns on the mailbox) and ``advisor_reason``
    why; releasing the mailbox clears it.
    """

    state: str | None = None
    since: str | None = None
    reason: str | None = None
    advisor_cap: int | None = None
    advisor_reason: str | None = None


class MailboxSyncState(BaseModel):
    """The worker's most recent report of a mailbox's sync.

    ``throttle_reason`` names which budget is exhausted while
    ``throttled_until`` is set: ``burst``, ``hourly``, ``daily``,
    ``org_daily`` or ``priority_daily``.
    """

    backfill_status: str | None = None
    backfill_synced: int | None = None
    backfill_since: str | None = None
    backfill_started_at: str | None = None
    backfill_completed_at: str | None = None
    throttled_until: str | None = None
    throttle_reason: str | None = None
    deferred: int | None = None
    folders_skipped_cap: int | None = None
    folders_skipped_conflict: int | None = None
    folder_coverage_observed_at: str | None = None
    last_synced_at: str | None = None


class PartnerMailboxEnablement(BaseModel):
    """What the partner managing the workspace lets one mailbox do.

    ``enablement`` is ``off``, ``warmup_only`` or ``sending_warmup`` (only
    the last may send campaigns). ``managed`` is ``True`` while the partner
    holds the mailbox, so members cannot remove or reconnect it.
    """

    email_account_id: str
    enablement: str | None = None
    managed: bool | None = None


class MailboxSyncPolicy(BaseModel):
    """The fair-use budget a mailbox syncs under.

    Resolved from the instance settings when the mailbox was loaded onto a
    worker, so a policy change reaches a mailbox on its next load.
    ``full_check_seconds`` is the interval between full checks of the
    mailbox (between push or IDLE wakeups), ``None`` for the worker's
    default.
    """

    backfill_days: int | None = None
    backfill_messages: int | None = None
    daily_messages: int | None = None
    org_daily_messages: int | None = None
    skip_folders: Sequence[str] = []
    full_check_seconds: int | None = None


class MailboxSyncFolder(BaseModel):
    """One folder the sync has seen on the server.

    ``name`` is what to use in ``skip_folders``; ``folder`` is the canonical
    folder it files under, which tells the special ones (that cannot be
    skipped) apart.
    """

    name: str | None = None
    folder: str | None = None


class MailboxSync(BaseModel):
    """Where a mailbox's import stands, and the budget it runs under.

    ``state`` is ``None`` until the worker has reported once. ``skip_folders``
    is the stored list of folders the sync leaves alone, and ``folders`` is
    what the worker last listed on the server, INBOX first (empty for Gmail
    and Outlook, which have no IMAP folder list).
    """

    state: MailboxSyncState | None = None
    policy: MailboxSyncPolicy | None = None
    skip_folders: Sequence[str] = []
    folders: Sequence[MailboxSyncFolder] = []


class MailboxSyncSettings(BaseModel):
    """The folder skip list as stored after :meth:`Emails.update_sync`."""

    skip_folders: Sequence[str] = []


class MailCertificate(BaseModel):
    """The certificate a mail server presented.

    ``fingerprint`` is the SHA-256 of the leaf's public key, lowercase hex.
    ``not_after`` is the expiry (RFC 3339). ``trusted`` is set when the chain
    also passes CA and host name verification.
    """

    fingerprint: str | None = None
    subject: str | None = None
    issuer: str | None = None
    not_after: str | None = None
    self_signed: bool | None = None
    trusted: bool | None = None


class MailboxServerCertificate(BaseModel):
    """One server's certificate policy on a mailbox.

    ``tls_unverified`` means the server is trusted on its own certificate,
    pinned by ``tls_pin``, rather than through a certificate authority.
    ``observed`` is what the server presented on a check, absent on a read.
    """

    host: str | None = None
    port: int | None = None
    tls_unverified: bool | None = None
    tls_pin: str | None = None
    observed: MailCertificate | None = None


class MailboxCertificates(BaseModel):
    """An SMTP/IMAP mailbox's certificate policy, per server."""

    smtp: MailboxServerCertificate | None = None
    imap: MailboxServerCertificate | None = None


class SendAsIdentity(BaseModel):
    """One address the provider has verified a mailbox to send as.

    ``is_primary`` marks the mailbox's own address, ``is_default`` the one the
    provider composes from by default. Sending as an unverified alias is
    refused by the provider, so those are offered but never selectable.
    """

    email: str | None = None
    name: str | None = None
    is_primary: bool | None = None
    is_default: bool | None = None
    verified: bool | None = None


class SendIdentity(BaseModel):
    """A mailbox's sending identity.

    ``supported`` is ``False`` for providers that cannot be asked (only Gmail
    exposes send-as identities and a stored signature), with an empty
    ``identities`` list. ``send_as_email`` is empty when the mailbox sends as
    ``mailbox_email``. ``signature_source`` is ``manual`` (written in Warmbly)
    or ``provider`` (imported).
    """

    supported: bool | None = None
    provider: str | None = None
    mailbox_email: str | None = None
    send_as_email: str | None = None
    identities: Sequence[SendAsIdentity] = []
    synced_at: str | None = None
    signature_source: str | None = None
    signature_imported_at: str | None = None


class SendPauseInfo(BaseModel):
    """Why a provider stopped a mailbox sending, and when it starts again.

    ``reason`` is ``rate_limited``, ``daily_limit``, ``sender_blocked`` or
    ``retry`` for a timed pause that ends at ``until``, or ``domain_auth``,
    ``permanent`` or ``authentication`` for a hold (``held`` is ``True``) that
    Warmbly retries at ``retry_at``; it is empty for a timed pause an earlier
    release recorded. ``resumable`` says :meth:`Emails.resume_sending` can lift
    it (an ``authentication`` hold needs a reconnect instead).
    ``provider_message`` is the refusal as the worker reported it.

    Reported as ``send_pause`` on the mailbox's analytics status.
    """

    reason: str | None = None
    held: bool | None = None
    until: str | None = None
    retry_at: str | None = None
    provider_message: str | None = None
    resumable: bool | None = None


class SendPauseRelease(BaseModel):
    """What :meth:`Emails.resume_sending` lifted.

    Both are ``False`` when nothing was paused.
    """

    hold_released: bool | None = None
    cooldown_cleared: bool | None = None


class EmailDirectTracking(BaseModel):
    """Whether hand-written unibox sends from a mailbox are tracked."""

    track_direct_mail: bool | None = None


class PremiumPoolPreference(BaseModel):
    """A mailbox's say over taking one of the workspace's Premium pool slots.

    ``premium_pool_preference`` is ``auto``, ``prefer`` or ``never``.
    """

    id: str | None = None
    premium_pool_preference: str | None = None


class BulkMailboxResult(BaseModel):
    """One mailbox's outcome in a bulk call.

    ``code`` and ``message`` are what the single-mailbox route would have
    answered; they are empty when ``ok`` is ``True``.
    """

    id: str | None = None
    ok: bool | None = None
    code: str | None = None
    message: str | None = None


class BulkMailboxResponse(BaseModel):
    """The outcome of a bulk mailbox call: a result per mailbox.

    One failure does not stop the rest, so check ``failed`` and ``results``.
    """

    succeeded: int | None = None
    failed: int | None = None
    results: Sequence[BulkMailboxResult] = []


class SendingBehavior(BaseModel):
    """A mailbox's human sending-behaviour profile.

    These are the *ranges* a mailbox rolls its workday from, not the rolled
    values: see :class:`SendingBehaviorPlan` for the day it actually rolled.
    Every minute-of-day value is minutes since local midnight in the mailbox's
    own timezone, and ``weekdays`` is a Monday-indexed bitmask (bit 0 is
    Monday, so ``31`` is Mon-Fri).
    """

    email_account_id: str | None = None
    enabled: bool | None = None
    daily_limit_min: int | None = None
    daily_limit_max: int | None = None
    hourly_limit_min: int | None = None
    hourly_limit_max: int | None = None
    gap_min_seconds: int | None = None
    gap_max_seconds: int | None = None
    work_start_min: int | None = None
    work_start_max: int | None = None
    work_end_min: int | None = None
    work_end_max: int | None = None
    lunch_enabled: bool | None = None
    lunch_earliest: int | None = None
    lunch_latest: int | None = None
    lunch_min_minutes: int | None = None
    lunch_max_minutes: int | None = None
    weekdays: int | None = None
    timezone: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class SendingBehaviorPlan(BaseModel):
    """The workday a mailbox actually rolled for the current local date.

    Rolled once per local day and never updated, so every scheduling pass
    through the day reads the same numbers. This is the read that answers "why
    is nothing sending right now": ``remaining_today`` is what the plan still
    allows, and ``lunch_start_minute`` / ``lunch_end_minute`` are ``None`` on a
    day with no break.
    """

    email_account_id: str | None = None
    plan_date: str | None = None
    timezone: str | None = None
    is_working_day: bool | None = None
    daily_limit: int | None = None
    hourly_limit: int | None = None
    work_start_minute: int | None = None
    work_end_minute: int | None = None
    lunch_start_minute: int | None = None
    lunch_end_minute: int | None = None
    gap_min_seconds: int | None = None
    gap_max_seconds: int | None = None
    sent_today: int | None = None
    remaining_today: int | None = None
    behavior: SendingBehavior | None = None
    created_at: str | None = None


class MailboxConnectWarmup(BaseModel):
    """The warmup a mailbox starts with as it connects.

    ``start``, ``max``, ``increase`` and ``reply_rate`` are ``None`` when the
    mailbox keeps its default for that setting.
    """

    enabled: bool | None = None
    start: int | None = None
    max: int | None = None
    increase: int | None = None
    reply_rate: int | None = None


class MailboxConnected(BaseModel):
    """A mailbox connected through the connect API.

    ``warmup_note`` says what of the requested warmup did not apply, empty
    when it all did. ``renewed`` is only sent by :meth:`Emails.connect_oauth`:
    ``True`` when the sign-in renewed a mailbox the workspace already had (its
    warmup is then left as it was).
    """

    mailbox: EmailAccount | None = None
    warmup_note: str | None = None
    renewed: bool | None = None


class MailboxConnectRow(BaseModel):
    """One row's outcome in a bulk connect.

    ``row`` is the 1-based position in the request. ``status`` is
    ``connected``, ``skipped`` (already connected), ``renewed`` (an OAuth
    sign-in that renewed an existing mailbox) or ``failed``, in which case
    ``code`` and ``message`` say why. On a connected row ``message`` may carry
    a warmup note. ``id`` is the mailbox id, absent on a failed row.
    """

    row: int | None = None
    email: str | None = None
    status: str | None = None
    code: str | None = None
    message: str | None = None
    id: str | None = None


class MailboxConnectSummary(BaseModel):
    """The counts of a bulk connect.

    The SMTP/IMAP batch counts ``skipped`` and the OAuth batch ``renewed``;
    the other one is ``None``.
    """

    total: int | None = None
    connected: int | None = None
    skipped: int | None = None
    renewed: int | None = None
    failed: int | None = None


class MailboxConnectBulkResult(BaseModel):
    """The outcome of a bulk connect: a row per mailbox and the counts.

    The call answers ``200`` even when rows fail, so check ``summary`` and
    each row's ``status``. ``allowance`` is the workspace's mailbox allowance
    after the batch, when the server reports it.
    """

    data: Sequence[MailboxConnectRow] = []
    summary: MailboxConnectSummary | None = None
    allowance: MailboxAllowance | None = None


class MailboxConnectLink(BaseModel):
    """A single-use sign-in link a mailbox owner opens to connect one mailbox.

    ``provider`` is ``gmail`` or ``outlook`` and ``email`` the address the
    sign-in must belong to, empty for any. ``status`` is ``pending``,
    ``connecting``, ``connected``, ``failed``, ``revoked`` or ``expired``;
    ``error_code`` says why a link failed and ``email_account_id`` names the
    mailbox it connected. ``url`` is returned once, by
    :meth:`Emails.create_connect_link`, and is hidden from ``repr`` because
    anyone holding it can connect a mailbox.
    """

    id: str
    organization_id: str | None = None
    created_by: str | None = None
    provider: str | None = None
    email: str | None = None
    warmup: MailboxConnectWarmup | None = None
    return_url: str | None = None
    status: str | None = None
    error_code: str | None = None
    email_account_id: str | None = None
    expires_at: str | None = None
    created_at: str | None = None
    completed_at: str | None = None
    url: str | None = Field(default=None, repr=False)


class MailboxOAuthApp(BaseModel):
    """A workspace's own OAuth client for one mailbox provider.

    The client secret is never returned; ``has_secret`` is ``False`` when it
    needs saving again (after an import that carried no secrets).
    ``redirect_url`` is the callback the client must register, and
    ``custom_redirect`` says the workspace chose it. ``mailboxes`` counts the
    mailboxes whose grant this client issued.
    """

    id: str
    organization_id: str | None = None
    provider: str | None = None
    client_id: str | None = None
    has_secret: bool | None = None
    app_name: str | None = None
    redirect_url: str | None = None
    custom_redirect: bool | None = None
    created_by: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    mailboxes: int | None = None


class MailboxOAuthApps(BaseModel):
    """The workspace's own OAuth clients and the default callbacks.

    ``callbacks`` maps a provider (``gmail``, ``outlook``) to the redirect URL
    a client registers when it does not choose its own.
    """

    data: Sequence[MailboxOAuthApp] = []
    callbacks: Mapping[str, str] = {}


class ClientConnectLink(BaseModel):
    """A link a client opens to connect mailboxes into the workspace.

    ``allowed_providers`` are among ``gmail``, ``outlook``, ``smtp_imap`` and
    ``vendor``. ``status`` is ``active``, ``expired``, ``revoked`` or
    ``exhausted`` (``mailboxes_connected`` reached ``max_mailboxes``).
    ``tag_ids`` are applied to each connected mailbox, and ``warmup`` starts
    warmup on it.
    """

    id: str
    organization_id: str | None = None
    created_by: str | None = None
    label: str | None = None
    allowed_providers: Sequence[str] = []
    max_mailboxes: int | None = None
    mailboxes_connected: int | None = None
    tag_ids: Sequence[str] = []
    warmup: bool | None = None
    expires_at: str | None = None
    revoked_at: str | None = None
    created_at: str | None = None
    last_used_at: str | None = None
    status: str | None = None


class ClientConnectLinkCreated(BaseModel):
    """A new client connect link and its URL.

    ``url`` is shown once and never again, and is hidden from ``repr``
    because anyone holding it can connect mailboxes to the workspace.
    """

    link: ClientConnectLink | None = None
    url: str | None = Field(default=None, repr=False)


class ClientConnectLinkUse(BaseModel):
    """One mailbox a client connected through a link.

    ``email_account_id`` is ``None`` once that mailbox has been removed.
    """

    id: str
    link_id: str | None = None
    email_account_id: str | None = None
    email: str | None = None
    provider: str | None = None
    connected_at: str | None = None


class ClientConnectLinkUses(BaseModel):
    """The mailboxes a client connect link connected."""

    data: Sequence[ClientConnectLinkUse] = []


class WarmupFilterTag(BaseModel):
    """The code appended to warmup mail a mailbox receives.

    ``tag`` is ``None`` when the filter tag is off.
    """

    tag: str | None = None


# -- mailbox imports ----------------------------------------------------------


class MailboxImportVendor(BaseModel):
    """The inbox vendor an import file was recognised as coming from."""

    id: str | None = None
    label: str | None = None


class MailboxImportColumn(BaseModel):
    """One column of an import file and the field it was mapped to.

    ``source`` says how the field was chosen and ``secret`` marks a column
    that holds passwords, whose ``samples`` are left out.
    """

    index: int | None = None
    header: str | None = None
    samples: Sequence[str] = []
    secret: bool | None = None
    field: str | None = None
    source: str | None = None
    confidence: float | None = None


class MailboxImportEndpoint(BaseModel):
    """An SMTP or IMAP server a row or domain connects through."""

    host: str | None = None
    port: int | None = None
    security: str | None = None
    username: str | None = None


class MailboxImportPreviewRow(BaseModel):
    """What one row of an import would do.

    ``status`` is ``ready``, ``needs_signin``, ``invalid``, ``existing`` or
    ``duplicate``; ``cause`` and ``problem`` say why a row cannot connect.
    """

    line: int | None = None
    email: str | None = None
    name: str | None = None
    mail_host: str | None = None
    auth_method: str | None = None
    status: str | None = None
    cause: str | None = None
    problem: str | None = None
    smtp: MailboxImportEndpoint | None = None
    imap: MailboxImportEndpoint | None = None


class MailboxImportDomainAuth(BaseModel):
    """A domain's SPF, DKIM and DMARC state."""

    state: str | None = None
    spf: bool | None = None
    dkim: bool | None = None
    dmarc: bool | None = None


class VendorDomainLink(BaseModel):
    """The inbox vendor account holding a domain, and what its API can do.

    ``forwarding`` is where the vendor forwards the domain's root, when it
    does. ``can_dns`` and ``dns_types`` say which records it can write.
    """

    vendor: str | None = None
    connection_id: str | None = None
    forwarding: str | None = None
    can_forward: bool | None = None
    can_unforward: bool | None = None
    forwarding_reviewed: bool | None = None
    can_dns: bool | None = None
    dns_types: Sequence[str] = []


class TrackingSuggestion(BaseModel):
    """The tracking host a domain can use.

    ``status`` is ``active`` (a mailbox here already uses it, verified),
    ``found`` (DNS already points it at this server) or ``suggested``.
    ``vendor_domain`` is set when a connected vendor account holds the domain.
    """

    host: str | None = None
    status: str | None = None
    cname_target: str | None = None
    vendor_domain: VendorDomainLink | None = None


class DNSRecord(BaseModel):
    """One DNS record a domain setting needs, and whether it is in place."""

    purpose: str | None = None
    type: str | None = None
    name: str | None = None
    value: str | None = None
    ok: bool | None = None
    optional: bool | None = None


class RedirectReach(BaseModel):
    """One HTTP check of whether visitors to the domain get the redirect.

    ``status`` is ``ok``, ``not_reaching``, ``https_error`` or
    ``unreachable``; ``hint`` names the likely cause (``not_routed``,
    ``host_header``, ``wrong_target``, ``certificate``, ``no_listener``,
    ``settling``, ``edge_record``, ``edge_inactive``).
    """

    status: str | None = None
    hint: str | None = None
    detail: str | None = None
    proxy: str | None = None
    checked_at: str | None = None


class RedirectWebsite(BaseModel):
    """Proof that the redirect target's website belongs to the workspace."""

    domain: str | None = None
    verified: bool | None = None
    record: DNSRecord | None = None


class DomainRedirect(BaseModel):
    """A sending domain's bare-domain redirect.

    ``served_by`` is ``instance`` or ``cloud``. ``records`` are the DNS records
    the redirect needs, and ``reach`` is the last check that a visitor gets it.
    """

    id: str | None = None
    domain: str | None = None
    target_url: str | None = None
    include_www: bool | None = None
    verified: bool | None = None
    verified_at: str | None = None
    last_checked_at: str | None = None
    last_error: str | None = None
    created_at: str | None = None
    records: Sequence[DNSRecord] = []
    served_by: str | None = None
    serve_host: str | None = None
    reach: RedirectReach | None = None
    target_active: bool | None = None
    target_inactive_reason: str | None = None
    website: RedirectWebsite | None = None


class MailboxImportDomain(BaseModel):
    """One domain of an import, with how its mailboxes sign in.

    ``password_auth`` says whether the host accepts the password as given;
    ``app_password_url`` is where to make an app password when it does not.
    """

    domain: str | None = None
    mail_host: str | None = None
    label: str | None = None
    source: str | None = None
    rows: int | None = None
    password_auth: str | None = None
    app_password_url: str | None = None
    smtp: MailboxImportEndpoint | None = None
    imap: MailboxImportEndpoint | None = None
    auth: MailboxImportDomainAuth | None = None
    tracking: TrackingSuggestion | None = None
    redirect: DomainRedirect | None = None
    vendor_domain: VendorDomainLink | None = None


class MailboxImportIssue(BaseModel):
    """A problem shared by several rows, and how to fix it."""

    cause: str | None = None
    title: str | None = None
    fix: str | None = None
    count: int | None = None
    lines: Sequence[int] = []


class MailboxImportSummary(BaseModel):
    """How many rows of a preview fall in each state."""

    total: int | None = None
    ready: int | None = None
    needs_signin: int | None = None
    invalid: int | None = None
    existing: int | None = None
    duplicate: int | None = None


class MailboxImportPreview(BaseModel):
    """What importing a file would do, without doing any of it.

    ``mapping`` maps a column index (as a string) to a field. ``allowance`` is
    the workspace's mailbox allowance, and ``max_rows`` the most rows one
    import takes.
    """

    format: str | None = None
    has_header: bool | None = None
    vendor: MailboxImportVendor | None = None
    columns: Sequence[MailboxImportColumn] = []
    mapping: dict[str, str] | None = None
    saved_mapping: bool | None = None
    summary: MailboxImportSummary | None = None
    rows: Sequence[MailboxImportPreviewRow] = []
    domains: Sequence[MailboxImportDomain] = []
    issues: Sequence[MailboxImportIssue] = []
    allowance: MailboxAllowance | None = None
    max_rows: int | None = None


class MailboxImportCounts(BaseModel):
    """How many rows of an import are in each state."""

    queued: int | None = None
    running: int | None = None
    connected: int | None = None
    updated: int | None = None
    skipped: int | None = None
    failed: int | None = None
    needs_signin: int | None = None
    cancelled: int | None = None


class MailboxImportCause(BaseModel):
    """Why some rows failed, how many, and whether a retry can help."""

    cause: str | None = None
    title: str | None = None
    fix: str | None = None
    count: int | None = None
    retryable: bool | None = None
    google: bool | None = None


class MailboxImport(BaseModel):
    """A background mailbox import and its progress.

    ``source`` is where the rows came from (a file, a vendor, a workspace
    grant). ``credentials_expire_at`` is when passwords held for unfinished
    rows are dropped. ``authorizing`` counts rows waiting on a sign-in, by
    provider.
    """

    id: str | None = None
    created_by: str | None = None
    status: str | None = None
    source: str | None = None
    filename: str | None = None
    vendor: str | None = None
    on_existing: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    finished_at: str | None = None
    credentials_expire_at: str | None = None
    total: int | None = None
    counts: MailboxImportCounts | None = None
    causes: Sequence[MailboxImportCause] = []
    authorizing: dict[str, int] | None = None


class MailboxImportRow(BaseModel):
    """One row of an import and how it went.

    ``status`` is ``queued``, ``running``, ``connected``, ``updated``,
    ``skipped``, ``failed``, ``needs_signin`` or ``cancelled``. ``fields`` (the
    uploaded columns) is only returned to dashboard sessions and reads
    ``None`` for an API key.
    """

    line: int | None = None
    email: str | None = None
    name: str | None = None
    mail_host: str | None = None
    status: str | None = None
    code: str | None = None
    cause: str | None = None
    message: str | None = None
    email_account_id: str | None = None
    retryable: bool | None = None
    fields: dict[str, str] | None = None
    updated_at: str | None = None


# -- mailbox grants -----------------------------------------------------------


class MailboxGrantConfig(BaseModel):
    """Whether this server can take Google and Microsoft administrator grants.

    ``google_missing`` and ``microsoft_missing`` name the settings an operator
    still has to fill in.
    """

    google_enabled: bool | None = None
    google_client_id: str | None = None
    google_scopes: Sequence[str] = []
    microsoft_enabled: bool | None = None
    google_missing: Sequence[str] = []
    microsoft_missing: Sequence[str] = []
    google_mailbox_client_id: str | None = None
    google_new_grants: bool | None = None


class MailboxGrant(BaseModel):
    """An administrator grant over a Google Workspace domain or Microsoft 365 tenant.

    ``provider`` is ``google`` or ``microsoft``. ``mailboxes`` counts the
    mailboxes connected through it, and ``purchased`` marks a grant that came
    with a domain bought through the store. ``covers_tenant`` is ``True`` when
    the tenant's administrator proved the grant, so ``domains`` grows as
    domains are added to the tenant.
    """

    id: str | None = None
    provider: str | None = None
    tenant: str | None = None
    admin_email: str | None = None
    domains: Sequence[str] = []
    status: str | None = None
    last_error: str | None = None
    verified_at: str | None = None
    created_at: str | None = None
    mailboxes: int | None = None
    purchased: bool | None = None
    covers_tenant: bool | None = None


class GoogleGrantStart(BaseModel):
    """How to prove control of a Google Workspace domain.

    ``method`` is ``signin`` (an administrator signs in at ``url``, then
    :meth:`Emails.finish_google_grant` takes ``state`` and the code) or
    ``dns``. The ``txt_name``/``txt_value`` record always works.
    """

    method: str | None = None
    url: str | None = None
    state: str | None = None
    txt_name: str | None = None
    txt_value: str | None = None


class MicrosoftConsentLink(BaseModel):
    """A Microsoft 365 administrator consent link.

    ``consented`` is ``True`` (and ``url`` ``None``) when the tenant already
    consented, so no link is needed.
    """

    url: str | None = None
    expires_at: str | None = None
    consented: bool | None = None


class GrantDirectoryUser(BaseModel):
    """One account in a granted domain or tenant.

    ``id`` is what :meth:`Emails.connect_grant_users` takes. ``upgrade`` marks
    a connected mailbox that signs in on its own; connecting it moves it onto
    the grant, keeping its history.
    """

    id: str | None = None
    email: str | None = None
    name: str | None = None
    enabled: bool | None = None
    connected: bool | None = None
    email_account_id: str | None = None
    upgrade: bool | None = None


class SigninMigrationMailbox(BaseModel):
    """A mailbox still on the per-mailbox Google sign-in."""

    id: str | None = None
    email: str | None = None
    name: str | None = None
    status: str | None = None
    vendor_connection_id: str | None = None
    vendor: str | None = None


class SigninMigration(BaseModel):
    """A domain's mailboxes on the retiring per-mailbox Google sign-in.

    ``kind`` is ``workspace`` (moves to an administrator's grant, ``grant_id``
    when one already covers the domain) or ``personal`` (moves to an app
    password).
    """

    domain: str | None = None
    kind: str | None = None
    grant_id: str | None = None
    mailboxes: Sequence[SigninMigrationMailbox] = []


class SigninMigrations(BaseModel):
    """Every domain with mailboxes left to move off the per-mailbox Google sign-in."""

    data: Sequence[SigninMigration] = []
    total: int | None = None


# -- sending domains ----------------------------------------------------------


class TrackingDomainUse(BaseModel):
    """A tracking host the domain's mailboxes use."""

    host: str | None = None
    verified: bool | None = None
    mailboxes: int | None = None


class SendingDomain(BaseModel):
    """A domain the workspace sends from, with its tracking and redirect state."""

    domain: str | None = None
    mailboxes: int | None = None
    mail_hosts: Sequence[str] = []
    auth_state: str | None = None
    auth_spf: bool | None = None
    auth_dkim: bool | None = None
    auth_dmarc: bool | None = None
    tracking_domains: Sequence[TrackingDomainUse] = []
    redirect: DomainRedirect | None = None
    vendors: Sequence[str] = []
    vendor_connection_ids: Sequence[str] = []
    vendor_domain: VendorDomainLink | None = None


class DomainTrackingResult(BaseModel):
    """A domain's tracking host after setting it, and how many mailboxes now use it."""

    tracking: TrackingDomainStatus | None = None
    mailboxes: int | None = None


class DomainSetupTracking(BaseModel):
    """One domain's tracking host after a bulk setup.

    ``via`` is ``vendor`` when the vendor wrote the CNAME, ``dns`` when it is
    yours to add (point it at ``cname_target``).
    """

    host: str | None = None
    via: str | None = None
    verified: bool | None = None
    mailboxes: int | None = None
    cname_target: str | None = None
    note: str | None = None
    error: str | None = None
    code: str | None = None


class DomainSetupRedirect(BaseModel):
    """One domain's root redirect after a bulk setup.

    ``via`` is ``vendor``, ``dns`` or ``cloud``. ``reviewed`` means the
    vendor's staff apply the forwarding later.
    """

    target_url: str | None = None
    via: str | None = None
    verified: bool | None = None
    reviewed: bool | None = None
    error: str | None = None
    code: str | None = None


class DomainSetupResult(BaseModel):
    """What one domain got from a bulk setup."""

    domain: str | None = None
    tracking: DomainSetupTracking | None = None
    redirect: DomainSetupRedirect | None = None


class DomainSetupResults(BaseModel):
    """A result per domain; one domain's refusal never stops the others."""

    data: Sequence[DomainSetupResult] = []


# -- inbox vendors ------------------------------------------------------------


class MailboxVendorField(BaseModel):
    """A credential field connecting a vendor asks for."""

    key: str | None = None
    label: str | None = None
    secret: bool | None = None
    required: bool | None = None
    help: str | None = None


class MailboxVendor(BaseModel):
    """A supported inbox vendor and what connecting it asks for.

    ``signs_in`` marks a vendor that can sign in again as its Google mailboxes.
    ``link`` marks one connected by approving a link on its site, with no key.
    """

    id: str | None = None
    label: str | None = None
    website: str | None = None
    key_help_url: str | None = None
    fields: Sequence[MailboxVendorField] = []
    signs_in: bool | None = None
    link: bool | None = None


class VendorConnection(BaseModel):
    """A saved inbox vendor account the workspace imports mailboxes from.

    ``auto_add`` connects new mailboxes on the vendor account as they appear.
    """

    id: str | None = None
    vendor: str | None = None
    label: str | None = None
    status: str | None = None
    last_error: str | None = None
    last_used_at: str | None = None
    created_at: str | None = None
    mailboxes: int | None = None
    agency_connection_id: str | None = None
    graphkit_account: bool | None = None
    auto_add: bool | None = None


class VendorMailbox(BaseModel):
    """A mailbox on a vendor account, and whether it is already connected here."""

    id: str | None = None
    email: str | None = None
    name: str | None = None
    domain: str | None = None
    provider: str | None = None
    status: str | None = None
    workspace: str | None = None
    admin: bool | None = None
    authorizing: bool | None = None
    connected: bool | None = None
    via_connection: bool | None = None
    email_account_id: str | None = None
    import_id: str | None = None


class VendorMailboxPage(BaseModel):
    """A vendor account's mailboxes.

    The counts and ``next_offset`` are only set when the call asked for a page
    with ``offset``, ``limit`` or ``status``.
    """

    data: Sequence[VendorMailbox] = []
    available_non_admin: int | None = None
    available_admin: int | None = None
    next_offset: int | None = None


class VendorReconnectMailbox(BaseModel):
    """Where one mailbox of a vendor reconnect stands.

    ``status`` ends at ``connected`` or ``failed``.
    """

    email_account_id: str | None = None
    email: str | None = None
    status: str | None = None
    message: str | None = None


class VendorReconnect(BaseModel):
    """A vendor reconnect, mailbox by mailbox."""

    data: Sequence[VendorReconnectMailbox] = []


class GraphKitPreparedLink(BaseModel):
    """A prepared GraphKit mailbox link session, finished by :meth:`Emails.complete_graphkit_vendor_link`."""

    session_id: str | None = None
    organization_id: str | None = None
    workspace_id: str | None = None
    expires_at: str | None = None


class GraphKitConnection(BaseModel):
    """The workspace's GraphKit connection and what the caller may link.

    ``connect_url`` is a non-secret start URL; ``reason`` says why something
    cannot be linked.
    """

    connected: bool | None = None
    connected_at: str | None = None
    workspace_id: str | None = None
    workspace_name: str | None = None
    tools: bool | None = None
    social: bool | None = None
    social_paused: bool | None = None
    mailboxes: bool | None = None
    can_link_social: bool | None = None
    can_link_mailboxes: bool | None = None
    can_connect: bool | None = None
    can_link_social_only: bool | None = None
    social_only: bool | None = None
    social_workspace_name: str | None = None
    social_settings_url: str | None = None
    reason: str | None = None
    connect_url: str | None = None


# -- mailbox sign-in ----------------------------------------------------------


class MailboxSigninGoogle(BaseModel):
    """The Google sign-in a mailbox can switch to."""

    client_id: str | None = None


class MailboxSigninVendor(BaseModel):
    """The vendor connection that can sign in again as the mailbox."""

    connection_id: str | None = None
    vendor: str | None = None
    label: str | None = None


class MailboxSigninGrant(BaseModel):
    """The administrator grant that covers the mailbox's domain."""

    id: str | None = None
    domain: str | None = None


class MailboxSigninOptions(BaseModel):
    """The sign-in switches that can succeed for a mailbox; ``None`` or ``False`` when one cannot."""

    google_signin: MailboxSigninGoogle | None = None
    app_password: bool | None = None
    vendor: MailboxSigninVendor | None = None
    grant: MailboxSigninGrant | None = None


class MailboxSigninSwitch(BaseModel):
    """The mailbox's last sign-in switch."""

    status: str | None = None
    message: str | None = None
    automatic: bool | None = None
    at: str | None = None


class MailboxSignin(BaseModel):
    """How a mailbox signs in and what it can switch to.

    ``method`` is ``google_signin``, ``google_grant``, ``app_password`` or
    ``other``. ``full_mail_access`` is set for a Google sign-in whose granted
    scopes are known. ``auto_switch`` marks a mailbox reconnected through its
    vendor without a click.
    """

    method: str | None = None
    full_mail_access: bool | None = None
    personal: bool | None = None
    managed: bool | None = None
    options: MailboxSigninOptions | None = None
    auto_switch: bool | None = None
    switch: MailboxSigninSwitch | None = None


def _import_parts(
    *,
    file: NotGivenOr[bytes],
    filename: str,
    content_type: str,
    text: NotGivenOr[str],
    mapping: NotGivenOr[Mapping[str, str]],
    import_options: NotGivenOr[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build the multipart parts a mailbox import preview or create takes.

    Every part is sent as multipart, even a pasted list with no file, since
    the server reads the request as a multipart form.
    """
    parts: dict[str, Any] = {}
    if is_given(file):
        parts["file"] = (filename, file, content_type)
    if is_given(text):
        parts["text"] = (None, text)
    if is_given(mapping):
        parts["mapping"] = (None, json.dumps(dict(mapping)))
    if is_given(import_options):
        parts["options"] = (None, json.dumps(dict(import_options)))
    return parts


def _behavior_body(
    *,
    enabled: NotGivenOr[bool],
    daily_limit_min: NotGivenOr[int],
    daily_limit_max: NotGivenOr[int],
    hourly_limit_min: NotGivenOr[int],
    hourly_limit_max: NotGivenOr[int],
    gap_min_seconds: NotGivenOr[int],
    gap_max_seconds: NotGivenOr[int],
    work_start_min: NotGivenOr[int],
    work_start_max: NotGivenOr[int],
    work_end_min: NotGivenOr[int],
    work_end_max: NotGivenOr[int],
    lunch_enabled: NotGivenOr[bool],
    lunch_earliest: NotGivenOr[int],
    lunch_latest: NotGivenOr[int],
    lunch_min_minutes: NotGivenOr[int],
    lunch_max_minutes: NotGivenOr[int],
    weekdays: NotGivenOr[int],
) -> dict[str, Any]:
    """Build the behaviour-profile patch; omitted fields keep their value."""
    return drop_not_given(
        {
            "enabled": enabled,
            "daily_limit_min": daily_limit_min,
            "daily_limit_max": daily_limit_max,
            "hourly_limit_min": hourly_limit_min,
            "hourly_limit_max": hourly_limit_max,
            "gap_min_seconds": gap_min_seconds,
            "gap_max_seconds": gap_max_seconds,
            "work_start_min": work_start_min,
            "work_start_max": work_start_max,
            "work_end_min": work_end_min,
            "work_end_max": work_end_max,
            "lunch_enabled": lunch_enabled,
            "lunch_earliest": lunch_earliest,
            "lunch_latest": lunch_latest,
            "lunch_min_minutes": lunch_min_minutes,
            "lunch_max_minutes": lunch_max_minutes,
            "weekdays": weekdays,
        }
    )


def _update_body(
    *,
    name: NotGivenOr[str],
    status: NotGivenOr[str],
    reply_to: NotGivenOr[str],
    timezone: NotGivenOr[str],
    tags: NotGivenOr[Sequence[str]],
    campaign_limit: NotGivenOr[int],
    min_wait_time: NotGivenOr[int],
    signature_plain: NotGivenOr[str],
    signature_html: NotGivenOr[str],
    signature_sync: NotGivenOr[bool],
    signature_code: NotGivenOr[bool],
    save_to_sent: NotGivenOr[bool],
    warmup: NotGivenOr[bool],
    warmup_base: NotGivenOr[int],
    warmup_max: NotGivenOr[int],
    warmup_increase: NotGivenOr[int],
    warmup_reply_rate: NotGivenOr[int],
    warmup_tag: NotGivenOr[str],
    warmup_start_time: NotGivenOr[str],
    warmup_end_time: NotGivenOr[str],
    warmup_days: NotGivenOr[int],
    warmup_volume_mode: NotGivenOr[str],
    send_as_email: NotGivenOr[str],
    test_mode: NotGivenOr[str],
    test_send_enabled: NotGivenOr[bool],
    test_receive_enabled: NotGivenOr[bool],
    shared_daily_limit: NotGivenOr[int],
    rolling_recipient_limit: NotGivenOr[int],
    send_recovery_resolution: NotGivenOr[Mapping[str, Any]],
    warmup_placement: NotGivenOr[str],
    warmup_folder: NotGivenOr[str],
    warmup_retention_days: NotGivenOr[int],
    relay_folder_moves: NotGivenOr[bool],
    external_warmup: NotGivenOr[bool],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "name": name,
            "status": status,
            "reply_to": reply_to,
            "timezone": timezone,
            "tags": tags,
            "campaign_limit": campaign_limit,
            "min_wait_time": min_wait_time,
            "signature_plain": signature_plain,
            "signature_html": signature_html,
            "signature_sync": signature_sync,
            "signature_code": signature_code,
            "save_to_sent": save_to_sent,
            "warmup": warmup,
            "warmup_base": warmup_base,
            "warmup_max": warmup_max,
            "warmup_increase": warmup_increase,
            "warmup_reply_rate": warmup_reply_rate,
            "warmup_tag": warmup_tag,
            "warmup_start_time": warmup_start_time,
            "warmup_end_time": warmup_end_time,
            "warmup_days": warmup_days,
            "warmup_volume_mode": warmup_volume_mode,
            "send_as_email": send_as_email,
            "test_mode": test_mode,
            "test_send_enabled": test_send_enabled,
            "test_receive_enabled": test_receive_enabled,
            "shared_daily_limit": shared_daily_limit,
            "rolling_recipient_limit": rolling_recipient_limit,
            "send_recovery_resolution": send_recovery_resolution,
            "warmup_placement": warmup_placement,
            "warmup_folder": warmup_folder,
            "warmup_retention_days": warmup_retention_days,
            "relay_folder_moves": relay_folder_moves,
            "external_warmup": external_warmup,
        }
    )


def _send_body(
    *,
    to: Sequence[str],
    subject: str,
    body_html: NotGivenOr[str],
    body_plain: NotGivenOr[str],
    cc: NotGivenOr[Sequence[str]],
    bcc: NotGivenOr[Sequence[str]],
    in_reply_to: NotGivenOr[Sequence[str]],
    thread_id: NotGivenOr[str],
    send_mode: NotGivenOr[str],
    scheduled_at: NotGivenOr[str],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "to": list(to),
            "cc": cc,
            "bcc": bcc,
            "subject": subject,
            "body_html": body_html,
            "body_plain": body_plain,
            "in_reply_to": in_reply_to,
            "thread_id": thread_id,
            "send_mode": send_mode,
            "scheduled_at": scheduled_at,
        }
    )


def _connect_smtp_body(
    *,
    email: str,
    smtp: Mapping[str, Any],
    imap: Mapping[str, Any],
    name: NotGivenOr[str],
    warmup: NotGivenOr[Mapping[str, Any]],
    warmup_days: NotGivenOr[int],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "email": email,
            "name": name,
            "smtp": dict(smtp),
            "imap": dict(imap),
            "warmup": warmup,
            "warmup_days": warmup_days,
        }
    )


def _connect_oauth_body(
    *,
    provider: str,
    refresh_token: NotGivenOr[str],
    code: NotGivenOr[str],
    redirect_uri: NotGivenOr[str],
    code_verifier: NotGivenOr[str],
    email: NotGivenOr[str],
    warmup: NotGivenOr[Mapping[str, Any]],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "provider": provider,
            "refresh_token": refresh_token,
            "code": code,
            "redirect_uri": redirect_uri,
            "code_verifier": code_verifier,
            "email": email,
            "warmup": warmup,
        }
    )


def _connect_link_body(
    *,
    provider: str,
    email: NotGivenOr[str],
    warmup: NotGivenOr[Mapping[str, Any]],
    return_url: NotGivenOr[str],
    expires_in_hours: NotGivenOr[int],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "provider": provider,
            "email": email,
            "warmup": warmup,
            "return_url": return_url,
            "expires_in_hours": expires_in_hours,
        }
    )


def _oauth_app_body(
    *,
    client_id: str,
    client_secret: NotGivenOr[str],
    app_name: NotGivenOr[str],
    redirect_url: NotGivenOr[str],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "app_name": app_name,
            "redirect_url": redirect_url,
        }
    )


def _client_link_body(
    *,
    providers: Sequence[str],
    max_mailboxes: int,
    label: NotGivenOr[str],
    expires_in_days: NotGivenOr[int],
    tag_ids: NotGivenOr[Sequence[str]],
    warmup: NotGivenOr[bool],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "label": label,
            "providers": list(providers),
            "max_mailboxes": max_mailboxes,
            "expires_in_days": expires_in_days,
            "tag_ids": tag_ids,
            "warmup": warmup,
        }
    )


def _put_idempotency(options: RequestOptions | None) -> RequestOptions | None:
    """Send ``options["idempotency_key"]`` on a ``PUT`` as well.

    The client only adds an ``Idempotency-Key`` to a ``POST`` on its own, so a
    ``PUT`` that the server replays by key carries it as a header here.
    """
    if not options or not options.get("idempotency_key"):
        return options
    merged = cast(RequestOptions, dict(options))
    headers: dict[str, Any] = dict(merged.get("headers") or {})
    if not any(key.lower() == "idempotency-key" for key in headers):
        headers["Idempotency-Key"] = merged["idempotency_key"]
    merged["headers"] = headers
    return merged


class Emails(SyncAPIResource):
    """Synchronous ``emails`` resource."""

    def list(
        self,
        *,
        q: NotGivenOr[str] = NOT_GIVEN,
        tag: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[EmailAccount]:
        """List connected email accounts (auto-paginating).

        Requires the ``READ_EMAILS`` permission. With only ``READ_UNIBOX`` the
        rows carry each mailbox's identity, signature, status and tags, and
        its settings read ``None``.

        Args:
            q: Search string matched against the address and display name.
            tag: Restrict to accounts carrying this tag.
            limit: Maximum number of accounts per page.
            cursor: Opaque pagination cursor from a previous page.
            options: Per-request overrides.
        """
        return self._get_api_list(
            "/emails",
            model=EmailAccount,
            query={"q": q, "tag": tag, "limit": limit, "cursor": cursor},
            options=options,
        )

    def list_partner_mailboxes(
        self, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[PartnerMailboxEnablement]:
        """List each mailbox's enablement in a workspace a partner manages.

        Read-only; the partner sets it. Empty for any other workspace. The
        list is not paginated; it is returned as a single page. Requires the
        ``READ_EMAILS`` permission.
        """
        return self._get_api_list(
            "/emails/partner", model=PartnerMailboxEnablement, options=options
        )

    def retrieve(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Retrieve a single email account by id."""
        return self._get(f"/emails/{email_id}", cast_to=EmailAccount, options=options)

    def update(
        self,
        email_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        reply_to: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_limit: NotGivenOr[int] = NOT_GIVEN,
        min_wait_time: NotGivenOr[int] = NOT_GIVEN,
        signature_plain: NotGivenOr[str] = NOT_GIVEN,
        signature_html: NotGivenOr[str] = NOT_GIVEN,
        signature_sync: NotGivenOr[bool] = NOT_GIVEN,
        signature_code: NotGivenOr[bool] = NOT_GIVEN,
        save_to_sent: NotGivenOr[bool] = NOT_GIVEN,
        warmup: NotGivenOr[bool] = NOT_GIVEN,
        warmup_base: NotGivenOr[int] = NOT_GIVEN,
        warmup_max: NotGivenOr[int] = NOT_GIVEN,
        warmup_increase: NotGivenOr[int] = NOT_GIVEN,
        warmup_reply_rate: NotGivenOr[int] = NOT_GIVEN,
        warmup_tag: NotGivenOr[str] = NOT_GIVEN,
        warmup_start_time: NotGivenOr[str] = NOT_GIVEN,
        warmup_end_time: NotGivenOr[str] = NOT_GIVEN,
        warmup_days: NotGivenOr[int] = NOT_GIVEN,
        warmup_volume_mode: NotGivenOr[str] = NOT_GIVEN,
        send_as_email: NotGivenOr[str] = NOT_GIVEN,
        test_mode: NotGivenOr[str] = NOT_GIVEN,
        test_send_enabled: NotGivenOr[bool] = NOT_GIVEN,
        test_receive_enabled: NotGivenOr[bool] = NOT_GIVEN,
        shared_daily_limit: NotGivenOr[int] = NOT_GIVEN,
        rolling_recipient_limit: NotGivenOr[int] = NOT_GIVEN,
        send_recovery_resolution: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        warmup_placement: NotGivenOr[str] = NOT_GIVEN,
        warmup_folder: NotGivenOr[str] = NOT_GIVEN,
        warmup_retention_days: NotGivenOr[int] = NOT_GIVEN,
        relay_folder_moves: NotGivenOr[bool] = NOT_GIVEN,
        external_warmup: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> EmailAccount:
        """Update an account's settings.

        Args:
            email_id: The account id.
            name: A new display name.
            status: ``"active"``, ``"inactive"``, or ``"revoked"``.
            reply_to: A ``Reply-To`` address for sends from this mailbox.
            timezone: An IANA timezone (e.g. ``"America/New_York"``).
            tags: Replacement list of tags.
            campaign_limit: Max campaign emails per day from this mailbox.
            min_wait_time: Minimum minutes between sends.
            signature_plain: Plain-text signature.
            signature_html: HTML signature.
            signature_sync: Keep the signature in sync with the provider.
            signature_code: Treat the HTML signature as raw code.
            save_to_sent: Copy sends from this mailbox into its Sent folder.
            warmup: Enable or disable warmup.
            warmup_base: Warmup emails per day at the start of the ramp.
                Changing it switches the mailbox to ``"manual"`` volume unless
                ``warmup_volume_mode`` is sent too.
            warmup_max: Warmup emails per day at the top of the ramp. Changing
                it switches the mailbox to ``"manual"`` volume unless
                ``warmup_volume_mode`` is sent too.
            warmup_increase: Daily ramp increment. Changing it switches the
                mailbox to ``"manual"`` volume unless ``warmup_volume_mode``
                is sent too.
            warmup_reply_rate: Target warmup reply rate, as a percentage.
            warmup_tag: The warmup pool tag.
            warmup_start_time: Daily warmup window start (``"HH:MM"``).
            warmup_end_time: Daily warmup window end (``"HH:MM"``).
            warmup_days: The weekdays warmup sends on, as a Monday-first bitmask:
                ``31`` is Monday to Friday, ``127`` every day and ``0`` follows
                the sending plan.
            warmup_volume_mode: ``"auto"`` writes the recommended ramp and,
                while a live campaign uses the mailbox, gives the campaign the
                send slots it needs; ``"manual"`` applies ``warmup_base``,
                ``warmup_increase`` and ``warmup_max`` as set.
            send_as_email: The verified provider alias to send from (see
                :meth:`identity`). An empty string clears it back to the
                mailbox's own address.
            test_mode: ``"legacy"``, ``"diagnostic"`` or ``"off"``.
            test_send_enabled: Allow this mailbox to send test mail.
            test_receive_enabled: Allow this mailbox to receive test mail.
            shared_daily_limit: A daily cap shared across campaigns.
            rolling_recipient_limit: A rolling cap on distinct recipients.
            send_recovery_resolution: Resolves a send safety hold with
                evidence: ``{"held_task_id", "held_reason", "evidence_type"}``
                plus optional ``message_id``, ``provider_msg_id``,
                ``thread_id``, ``evidence_task_id`` and
                ``confirmation_reference``.
            warmup_placement: Where warmup mail lands: ``"folder"``,
                ``"inbox"`` or ``"archive"``.
            warmup_folder: The destination for ``"folder"`` placement. An
                empty string goes back to the instance default.
            warmup_retention_days: How long warmup mail is kept in the
                mailbox; ``0`` goes back to the instance setting.
            relay_folder_moves: Move filed conversations in the mailbox too.
            external_warmup: Mark the mailbox as warmed by another service. Only
                the Advisor reads it; Warmbly warmup is not changed.
            options: Per-request overrides.
        """
        return self._patch(
            f"/emails/{email_id}",
            cast_to=EmailAccount,
            body=_update_body(
                name=name,
                status=status,
                reply_to=reply_to,
                timezone=timezone,
                tags=tags,
                campaign_limit=campaign_limit,
                min_wait_time=min_wait_time,
                signature_plain=signature_plain,
                signature_html=signature_html,
                signature_sync=signature_sync,
                signature_code=signature_code,
                save_to_sent=save_to_sent,
                warmup=warmup,
                warmup_base=warmup_base,
                warmup_max=warmup_max,
                warmup_increase=warmup_increase,
                warmup_reply_rate=warmup_reply_rate,
                warmup_tag=warmup_tag,
                warmup_start_time=warmup_start_time,
                warmup_end_time=warmup_end_time,
                warmup_days=warmup_days,
                warmup_volume_mode=warmup_volume_mode,
                send_as_email=send_as_email,
                test_mode=test_mode,
                test_send_enabled=test_send_enabled,
                test_receive_enabled=test_receive_enabled,
                shared_daily_limit=shared_daily_limit,
                rolling_recipient_limit=rolling_recipient_limit,
                send_recovery_resolution=send_recovery_resolution,
                warmup_placement=warmup_placement,
                warmup_folder=warmup_folder,
                warmup_retention_days=warmup_retention_days,
                relay_folder_moves=relay_folder_moves,
                external_warmup=external_warmup,
            ),
            options=options,
        )

    def delete(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccountDeleted:
        """Disconnect and delete an email account."""
        return self._delete(
            f"/emails/{email_id}", cast_to=EmailAccountDeleted, options=options
        )

    def bulk_tag(
        self,
        *,
        email_ids: Sequence[str],
        add_tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        remove_tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkTagResult:
        """Add and/or remove tags across many mailboxes at once.

        Set semantics, so the call is naturally idempotent.

        Args:
            email_ids: The mailboxes to update (max 1000).
            add_tags: Tags to add (max 100).
            remove_tags: Tags to remove (max 100).
        """
        return self._patch(
            "/emails/tags",
            cast_to=BulkTagResult,
            body=drop_not_given(
                {
                    "email_ids": list(email_ids),
                    "add_tags": add_tags,
                    "remove_tags": remove_tags,
                }
            ),
            options=options,
        )

    def track(
        self,
        email_id: str,
        *,
        domain: str,
        options: RequestOptions | None = None,
    ) -> TrackingDomainStatus:
        """Set the custom open/click tracking domain for an account.

        Args:
            email_id: The account id.
            domain: The custom tracking domain. Pass an empty string to clear
                it and fall back to the shared domain.
        """
        return self._patch(
            f"/emails/{email_id}/track",
            cast_to=TrackingDomainStatus,
            query={"domain": domain},
            options=options,
        )

    def warmup_start(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Start warmup for an account."""
        return self._post(
            f"/emails/{email_id}/warmup/start", cast_to=EmailAccount, options=options
        )

    def warmup_pause(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Pause warmup for an account."""
        return self._post(
            f"/emails/{email_id}/warmup/pause", cast_to=EmailAccount, options=options
        )

    def warmup_resume(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Resume a paused warmup for an account."""
        return self._post(
            f"/emails/{email_id}/warmup/resume", cast_to=EmailAccount, options=options
        )

    def warmup_stop(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Stop warmup for an account."""
        return self._post(
            f"/emails/{email_id}/warmup/stop", cast_to=EmailAccount, options=options
        )

    def warmup_ban_status(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> WarmupBanStatus:
        """Get the warmup ban / blocklist status for an account."""
        return self._get(
            f"/emails/{email_id}/warmup/ban-status",
            cast_to=WarmupBanStatus,
            options=options,
        )

    def warmup_appeal(
        self,
        email_id: str,
        *,
        reason: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> WarmupAppeal:
        """Appeal a warmup ban.

        Args:
            email_id: The account id.
            reason: An explanation supporting the appeal.
        """
        return self._post(
            f"/emails/{email_id}/warmup/appeal",
            cast_to=WarmupAppeal,
            body=drop_not_given({"reason": reason}),
            options=options,
        )

    def auth_check(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAuthCheck:
        """Run a deliverability authentication check (SPF/DKIM/DMARC)."""
        return self._get(
            f"/emails/{email_id}/auth-check",
            cast_to=EmailAuthCheck,
            options=options,
        )

    def refresh_auth_check(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAuthCheck:
        """Re-run the authentication check and record the verdict.

        Recording it is what lifts the cold-send and warmup gate, so this needs
        a write scope where :meth:`auth_check` only needs a read.
        """
        return self._post(
            f"/emails/{email_id}/auth-check",
            cast_to=EmailAuthCheck,
            options=options,
        )

    def tracking_domain(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> TrackingDomainStatus:
        """Read the mailbox's tracking-domain state and the CNAME target.

        Does no DNS work; :meth:`verify_tracking_domain` is the live check.
        """
        return self._get(
            f"/emails/{email_id}/track",
            cast_to=TrackingDomainStatus,
            options=options,
        )

    def verify_tracking_domain(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> TrackingDomainStatus:
        """Re-resolve the stored tracking domain and persist the verdict."""
        return self._post(
            f"/emails/{email_id}/track/verify",
            cast_to=TrackingDomainStatus,
            options=options,
        )

    def hold(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendLifecycleState:
        """Take the mailbox out of campaign sending until it is released.

        Warmup is untouched, so the mailbox keeps its reputation while it sits
        out. Bodyless and idempotent.
        """
        return self._post(
            f"/emails/{email_id}/hold", cast_to=SendLifecycleState, options=options
        )

    def release(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendLifecycleState:
        """Put a held or resting mailbox back into campaign rotation.

        Where it lands is up to its warmup health: an unhealthy mailbox comes
        back as ``resting`` rather than ``active``.
        """
        return self._post(
            f"/emails/{email_id}/release", cast_to=SendLifecycleState, options=options
        )

    def sync(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> MailboxSync:
        """Report where the mailbox's import stands and what is holding it."""
        return self._get(
            f"/emails/{email_id}/sync", cast_to=MailboxSync, options=options
        )

    def update_sync(
        self,
        email_id: str,
        *,
        skip_folders: Sequence[str],
        options: RequestOptions | None = None,
    ) -> MailboxSyncSettings:
        """Replace the folders the mailbox's sync leaves alone (IMAP only).

        The list is the desired state, so a retry converges. Mail already
        stored from a newly skipped folder is removed and the mailbox is
        re-shipped to its worker, so the change applies on the next pass.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_id: The account id.
            skip_folders: Folder names as :meth:`sync` lists them (at most
                50), matched without regard to case; each also covers its
                subfolders. ``INBOX`` and the sent, drafts, spam, trash and
                archive folders are refused with ``invalid_sync_folder``.
        """
        return self._put(
            f"/emails/{email_id}/sync",
            cast_to=MailboxSyncSettings,
            body={"skip_folders": list(skip_folders)},
            options=options,
        )

    def certificates(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> MailboxCertificates:
        """Read an SMTP/IMAP mailbox's certificate policy for each server.

        Contacts no server. A Gmail or Outlook mailbox answers ``400``, since
        it has no certificate choice.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get(
            f"/emails/{email_id}/certificates",
            cast_to=MailboxCertificates,
            options=options,
        )

    def identity(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendIdentity:
        """Read which addresses the mailbox may send as and which it uses.

        Stored state only: the provider is not called. Also says where the
        stored signature came from.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get(
            f"/emails/{email_id}/identity", cast_to=SendIdentity, options=options
        )

    def refresh_identity(
        self,
        email_id: str,
        *,
        import_signature: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SendIdentity:
        """Re-read the send-as list from the provider and store it (Gmail only).

        Storing the list is what a ``send_as_email`` choice is validated
        against, so this needs a write permission. It writes exactly what the
        provider currently says, so a retry converges.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_id: The account id.
            import_signature: Also replace the stored signature with the one
                configured at the provider.
        """
        return self._post(
            f"/emails/{email_id}/identity/refresh",
            cast_to=SendIdentity,
            body=drop_not_given({"import_signature": import_signature}),
            options=options,
        )

    def resume_sending(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendPauseRelease:
        """Lift a provider pause on the mailbox's campaign sending.

        Ends a timed pause (``rate_limited``, ``daily_limit``,
        ``sender_blocked``, ``retry``) and releases a ``permanent`` or
        ``domain_auth`` hold. An ``authentication`` hold is cleared by
        reconnecting the mailbox, and an unconfirmed or ``conflict`` hold keeps
        its own recovery. If the provider still refuses, the next send pauses
        the mailbox again. Bodyless and idempotent.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._post(
            f"/emails/{email_id}/resume-sending",
            cast_to=SendPauseRelease,
            options=options,
        )

    def set_premium_pool_preference(
        self,
        email_id: str,
        *,
        preference: str,
        options: RequestOptions | None = None,
    ) -> PremiumPoolPreference:
        """Set whether the mailbox should take a Premium pool slot.

        ``"auto"`` takes a free slot once the mailbox qualifies, ``"prefer"``
        ranks it ahead of the workspace's other qualifying mailboxes, and
        ``"never"`` keeps it in the Regular pool and gives up any slot it holds
        at once. No preference lowers the bar a mailbox has to meet; the next
        sweep, within 15 minutes, applies ``"auto"`` and ``"prefer"``. The
        value is stored as sent, so a retry is safe.

        Any other value raises :class:`~warmbly.BadRequestError` with code
        ``invalid_premium_pool_preference``. An instance without the Premium
        pool answers ``409`` ``premium_pool_unavailable``.

        Requires the ``WRITE_EMAILS`` permission (member permission
        ``manage_emails``).
        """
        return self._patch(
            f"/emails/{email_id}/premium-pool",
            cast_to=PremiumPoolPreference,
            body={"preference": preference},
            options=options,
        )

    def update_direct_tracking(
        self,
        email_id: str,
        *,
        enabled: bool,
        options: RequestOptions | None = None,
    ) -> EmailDirectTracking:
        """Switch open and click tracking on hand-written unibox sends.

        Off by default, and per mailbox: a pixel belongs in a cold sequence
        more comfortably than in a one-to-one reply.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._patch(
            f"/emails/{email_id}/direct-tracking",
            cast_to=EmailDirectTracking,
            body={"enabled": enabled},
            options=options,
        )

    def bulk_delete(
        self,
        *,
        email_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Delete many mailboxes through the single delete path.

        Answers a result per mailbox, so one failure does not stop the rest.
        Retrying is safe: a mailbox already removed answers ``not_found`` in
        its row.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_ids: The mailboxes to delete (1 to 500).
        """
        return self._post(
            "/emails/bulk/delete",
            cast_to=BulkMailboxResponse,
            body={"email_ids": list(email_ids)},
            options=options,
        )

    def bulk_status(
        self,
        *,
        email_ids: Sequence[str],
        status: str,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Switch many mailboxes on or off.

        Sets a state, so a retry converges on the same result.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_ids: The mailboxes to update (1 to 500).
            status: ``"active"`` or ``"inactive"``.
        """
        return self._post(
            "/emails/bulk/status",
            cast_to=BulkMailboxResponse,
            body={"email_ids": list(email_ids), "status": status},
            options=options,
        )

    def bulk_warmup(
        self,
        *,
        email_ids: Sequence[str],
        action: str,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Start, pause, resume or stop warmup on many mailboxes.

        Each action sets a state, so a retry converges on the same result.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_ids: The mailboxes to act on (1 to 500).
            action: ``"start"``, ``"pause"``, ``"resume"`` or ``"stop"``.
        """
        return self._post(
            "/emails/bulk/warmup",
            cast_to=BulkMailboxResponse,
            body={"email_ids": list(email_ids), "action": action},
            options=options,
        )

    def allowance(self, *, options: RequestOptions | None = None) -> MailboxAllowance:
        """Report how many mailboxes the workspace holds and may hold."""
        return self._get("/emails/allowance", cast_to=MailboxAllowance, options=options)

    def behavior(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendingBehavior:
        """Read a mailbox's sending-behaviour profile.

        A mailbox that has never been configured reads back the defaults, so
        the object is always complete.
        """
        return self._get(
            f"/emails/{email_id}/behavior", cast_to=SendingBehavior, options=options
        )

    def update_behavior(
        self,
        email_id: str,
        *,
        enabled: NotGivenOr[bool] = NOT_GIVEN,
        daily_limit_min: NotGivenOr[int] = NOT_GIVEN,
        daily_limit_max: NotGivenOr[int] = NOT_GIVEN,
        hourly_limit_min: NotGivenOr[int] = NOT_GIVEN,
        hourly_limit_max: NotGivenOr[int] = NOT_GIVEN,
        gap_min_seconds: NotGivenOr[int] = NOT_GIVEN,
        gap_max_seconds: NotGivenOr[int] = NOT_GIVEN,
        work_start_min: NotGivenOr[int] = NOT_GIVEN,
        work_start_max: NotGivenOr[int] = NOT_GIVEN,
        work_end_min: NotGivenOr[int] = NOT_GIVEN,
        work_end_max: NotGivenOr[int] = NOT_GIVEN,
        lunch_enabled: NotGivenOr[bool] = NOT_GIVEN,
        lunch_earliest: NotGivenOr[int] = NOT_GIVEN,
        lunch_latest: NotGivenOr[int] = NOT_GIVEN,
        lunch_min_minutes: NotGivenOr[int] = NOT_GIVEN,
        lunch_max_minutes: NotGivenOr[int] = NOT_GIVEN,
        weekdays: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SendingBehavior:
        """Update a mailbox's behaviour profile.

        Omitted fields keep their stored value, so switching the profile on
        does not mean resending every range. A range that cannot produce a
        sane workday is a 400 naming the field.

        Args:
            email_id: The mailbox id.
            enabled: Whether the profile shapes this mailbox's sending.
            daily_limit_min: Fewest cold sends a rolled day may target (1-500).
            daily_limit_max: Most cold sends a rolled day may target (1-500).
            hourly_limit_min: Low end of the hourly ceiling band (1-200).
            hourly_limit_max: High end of the hourly ceiling band (1-200).
            gap_min_seconds: Shortest gap between two sends (30-86400).
            gap_max_seconds: Longest gap between two sends (30-86400).
            work_start_min: Earliest the workday may start, in minutes since
                local midnight.
            work_start_max: Latest the workday may start. Must still precede
                *work_end_min*.
            work_end_min: Earliest the workday may end.
            work_end_max: Latest the workday may end.
            lunch_enabled: Whether the day carries a break.
            lunch_earliest: Earliest the break may start.
            lunch_latest: Latest the break may start.
            lunch_min_minutes: Shortest break (0-240).
            lunch_max_minutes: Longest break (0-240). The break must fit inside
                the shortest possible workday.
            weekdays: Monday-indexed sending-day bitmask (bit 0 is Monday).
        """
        return self._put(
            f"/emails/{email_id}/behavior",
            cast_to=SendingBehavior,
            body=_behavior_body(
                enabled=enabled,
                daily_limit_min=daily_limit_min,
                daily_limit_max=daily_limit_max,
                hourly_limit_min=hourly_limit_min,
                hourly_limit_max=hourly_limit_max,
                gap_min_seconds=gap_min_seconds,
                gap_max_seconds=gap_max_seconds,
                work_start_min=work_start_min,
                work_start_max=work_start_max,
                work_end_min=work_end_min,
                work_end_max=work_end_max,
                lunch_enabled=lunch_enabled,
                lunch_earliest=lunch_earliest,
                lunch_latest=lunch_latest,
                lunch_min_minutes=lunch_min_minutes,
                lunch_max_minutes=lunch_max_minutes,
                weekdays=weekdays,
            ),
            options=options,
        )

    def behavior_plan(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendingBehaviorPlan:
        """Read the workday this mailbox rolled for the current local date."""
        return self._get(
            f"/emails/{email_id}/behavior/plan",
            cast_to=SendingBehaviorPlan,
            options=options,
        )

    def verify(
        self, *, email: str, options: RequestOptions | None = None
    ) -> EmailVerification:
        """Verify an address before sending to it.

        Runs syntax, MX, SMTP RCPT probe, and catch-all detection from a
        non-sending IP, so it never risks a sending mailbox's reputation.
        """
        return self._post(
            "/emails/verify",
            cast_to=EmailVerification,
            body={"email": email},
            options=options,
        )

    def send(
        self,
        email_id: str,
        *,
        to: Sequence[str],
        subject: str,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        in_reply_to: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        thread_id: NotGivenOr[str] = NOT_GIVEN,
        send_mode: NotGivenOr[str] = NOT_GIVEN,
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> EmailSendResult:
        """Send a one-off email from this mailbox.

        Args:
            email_id: The id of the mailbox to send from.
            to: Recipient addresses (at least one).
            subject: The email subject.
            body_html: The HTML body.
            body_plain: The plain-text body.
            in_reply_to: ``Message-ID`` values to thread under.
            thread_id: The thread to attach the message to.
            send_mode: ``"instant"`` (the default), ``"smart"`` to slot into
                the mailbox's next scheduler gap, or ``"scheduled"`` to send at
                *scheduled_at*.
            scheduled_at: RFC 3339 send time, at most 29 days out.
        """
        return self._post(
            f"/emails/{email_id}/send",
            cast_to=EmailSendResult,
            body=_send_body(
                to=to,
                subject=subject,
                body_html=body_html,
                body_plain=body_plain,
                cc=cc,
                bcc=bcc,
                in_reply_to=in_reply_to,
                thread_id=thread_id,
                send_mode=send_mode,
                scheduled_at=scheduled_at,
            ),
            options=options,
        )

    # -- connect API -------------------------------------------------------

    def connect_smtp_imap(
        self,
        *,
        email: str,
        smtp: Mapping[str, Any],
        imap: Mapping[str, Any],
        name: NotGivenOr[str] = NOT_GIVEN,
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        warmup_days: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnected:
        """Connect one SMTP/IMAP mailbox with its credentials.

        The servers are checked before the mailbox is saved. Requires the
        ``CONNECT_EMAILS`` permission.

        Args:
            email: The mailbox address.
            smtp: The outgoing server: ``{"username", "password", "host",
                "port"}`` plus optional ``security``, ``tls_unverified`` and
                ``tls_pin``.
            imap: The incoming server, shaped like *smtp*.
            name: The sender display name.
            warmup: Starts warmup as the mailbox connects: ``{"enabled": True}``
                plus optional ``start``, ``max``, ``increase`` and
                ``reply_rate`` (1-100); an omitted setting keeps the default.
            warmup_days: The weekdays warmup sends on, as on :meth:`update`.
                Setting it alone leaves warmup off.
            options: Per-request overrides.
        """
        return self._post(
            "/emails/connect/smtp-imap",
            cast_to=MailboxConnected,
            body=_connect_smtp_body(
                email=email,
                smtp=smtp,
                imap=imap,
                name=name,
                warmup=warmup,
                warmup_days=warmup_days,
            ),
            options=options,
        )

    def connect_smtp_imap_bulk(
        self,
        *,
        accounts: Sequence[Mapping[str, Any]],
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnectBulkResult:
        """Connect up to 50 SMTP/IMAP mailboxes with one warmup setting.

        Answers with a row per account; one failure does not stop the rest,
        and an account that is already connected is ``skipped``. Requires the
        ``CONNECT_EMAILS`` permission.

        Args:
            accounts: The mailboxes, each ``{"email", "smtp", "imap"}`` plus
                an optional ``name`` and ``warmup_days``, shaped like
                :meth:`connect_smtp_imap`.
            warmup: The warmup every connected mailbox starts with, shaped
                like :meth:`connect_smtp_imap`'s *warmup*.
            options: Per-request overrides.
        """
        return self._post(
            "/emails/connect/smtp-imap/bulk",
            cast_to=MailboxConnectBulkResult,
            body=drop_not_given(
                {"accounts": [dict(a) for a in accounts], "warmup": warmup}
            ),
            options=options,
        )

    def connect_oauth(
        self,
        *,
        provider: str,
        refresh_token: NotGivenOr[str] = NOT_GIVEN,
        code: NotGivenOr[str] = NOT_GIVEN,
        redirect_uri: NotGivenOr[str] = NOT_GIVEN,
        code_verifier: NotGivenOr[str] = NOT_GIVEN,
        email: NotGivenOr[str] = NOT_GIVEN,
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnected:
        """Connect the mailbox a sign-in through the workspace's own OAuth app completed.

        Hand over a *refresh_token*, or an authorization *code* with the
        *redirect_uri* (and PKCE *code_verifier*) it was issued for. A mailbox
        the workspace already has gets its token renewed (``renewed`` is
        ``True`` and its warmup is left as it is). Requires the
        ``CONNECT_EMAILS`` permission.

        Args:
            provider: ``"gmail"`` or ``"outlook"``.
            refresh_token: A refresh token the app obtained.
            code: An authorization code, instead of a refresh token.
            redirect_uri: The redirect URI *code* was issued for.
            code_verifier: The PKCE verifier *code* was issued with.
            email: When set, the address the sign-in must belong to.
            warmup: Shaped like :meth:`connect_smtp_imap`'s *warmup*.
            options: Per-request overrides.
        """
        return self._post(
            "/emails/connect/oauth",
            cast_to=MailboxConnected,
            body=_connect_oauth_body(
                provider=provider,
                refresh_token=refresh_token,
                code=code,
                redirect_uri=redirect_uri,
                code_verifier=code_verifier,
                email=email,
                warmup=warmup,
            ),
            options=options,
        )

    def connect_oauth_bulk(
        self,
        *,
        grants: Sequence[Mapping[str, Any]],
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnectBulkResult:
        """Hand over up to 50 completed OAuth sign-ins with one warmup setting.

        Answers with a row per sign-in (``connected``, ``renewed`` or
        ``failed``). Requires the ``CONNECT_EMAILS`` permission.

        Args:
            grants: The sign-ins, each shaped like :meth:`connect_oauth`'s
                arguments: ``{"provider", "refresh_token"}`` or
                ``{"provider", "code", "redirect_uri", "code_verifier"}``,
                plus an optional ``email``.
            warmup: Shaped like :meth:`connect_smtp_imap`'s *warmup*.
            options: Per-request overrides.
        """
        return self._post(
            "/emails/connect/oauth/bulk",
            cast_to=MailboxConnectBulkResult,
            body=drop_not_given(
                {"grants": [dict(g) for g in grants], "warmup": warmup}
            ),
            options=options,
        )

    def create_connect_link(
        self,
        *,
        provider: str,
        email: NotGivenOr[str] = NOT_GIVEN,
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        return_url: NotGivenOr[str] = NOT_GIVEN,
        expires_in_hours: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnectLink:
        """Create a single-use sign-in link that connects one mailbox.

        The link's ``url`` is in this response only. Requires the
        ``CONNECT_EMAILS`` permission.

        Args:
            provider: ``"gmail"`` or ``"outlook"``.
            email: The address the sign-in must belong to.
            warmup: Shaped like :meth:`connect_smtp_imap`'s *warmup*.
            return_url: An ``https`` URL the owner is sent back to afterwards.
            expires_in_hours: How long the link stays open, 1 to 168
                (default 72).
            options: Per-request overrides.
        """
        return self._post(
            "/emails/connect/links",
            cast_to=MailboxConnectLink,
            body=_connect_link_body(
                provider=provider,
                email=email,
                warmup=warmup,
                return_url=return_url,
                expires_in_hours=expires_in_hours,
            ),
            options=options,
        )

    def list_connect_links(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[MailboxConnectLink]:
        """List the workspace's sign-in links, newest first (auto-paginating).

        Requires the ``CONNECT_EMAILS`` permission.

        Args:
            limit: Links per page, 1 to 100 (default 25).
            cursor: Opaque pagination cursor from a previous page.
            options: Per-request overrides.
        """
        return self._get_api_list(
            "/emails/connect/links",
            model=MailboxConnectLink,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    def retrieve_connect_link(
        self, link_id: str, *, options: RequestOptions | None = None
    ) -> MailboxConnectLink:
        """Retrieve one sign-in link (without its URL).

        Requires the ``CONNECT_EMAILS`` permission.
        """
        return self._get(
            f"/emails/connect/links/{link_id}",
            cast_to=MailboxConnectLink,
            options=options,
        )

    def revoke_connect_link(
        self, link_id: str, *, options: RequestOptions | None = None
    ) -> MailboxConnectLink:
        """Revoke a sign-in link and return it as it now stands.

        A link that already connected its mailbox is left as it is. Requires
        the ``CONNECT_EMAILS`` permission.
        """
        return self._delete(
            f"/emails/connect/links/{link_id}",
            cast_to=MailboxConnectLink,
            options=options,
        )

    def list_oauth_apps(
        self, *, options: RequestOptions | None = None
    ) -> MailboxOAuthApps:
        """List the workspace's own Google and Microsoft OAuth clients.

        Secrets are never included. Requires the ``CONNECT_EMAILS``
        permission (Partnership plan only).
        """
        return self._get(
            "/emails/oauth-apps", cast_to=MailboxOAuthApps, options=options
        )

    def put_oauth_app(
        self,
        provider: str,
        *,
        client_id: str,
        client_secret: NotGivenOr[str] = NOT_GIVEN,
        app_name: NotGivenOr[str] = NOT_GIVEN,
        redirect_url: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxOAuthApp:
        """Save the workspace's own OAuth client for a mailbox provider.

        Mailboxes then sign in through this client instead of Warmbly's.
        Requires the ``CONNECT_EMAILS`` permission (Partnership plan only).

        Args:
            provider: ``"gmail"`` or ``"outlook"``.
            client_id: The OAuth client id.
            client_secret: The client secret; omitted or empty keeps the
                stored one.
            app_name: A display name for the client.
            redirect_url: A custom callback the client registered; omitted
                uses the default from :meth:`list_oauth_apps`.
            options: Per-request overrides.
        """
        return self._put(
            f"/emails/oauth-apps/{provider}",
            cast_to=MailboxOAuthApp,
            body=_oauth_app_body(
                client_id=client_id,
                client_secret=client_secret,
                app_name=app_name,
                redirect_url=redirect_url,
            ),
            options=options,
        )

    def delete_oauth_app(
        self, provider: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove the workspace's own OAuth client for a provider (``204``).

        Refused while mailboxes still hold grants it issued. Requires the
        ``CONNECT_EMAILS`` permission (Partnership plan only).

        Args:
            provider: ``"gmail"`` or ``"outlook"``.
            options: Per-request overrides.
        """
        return self._delete(
            f"/emails/oauth-apps/{provider}", cast_to=type(None), options=options
        )

    # -- client connect links ----------------------------------------------

    def create_client_link(
        self,
        *,
        providers: Sequence[str],
        max_mailboxes: int,
        label: NotGivenOr[str] = NOT_GIVEN,
        expires_in_days: NotGivenOr[int] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        warmup: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ClientConnectLinkCreated:
        """Create a link a client uses to connect mailboxes without an account.

        The ``url`` is in this response only. A retry with the same
        ``Idempotency-Key`` (sent automatically, or pass
        ``options={"idempotency_key": ...}``) replays the same link. Requires
        the ``WRITE_EMAILS`` permission.

        Args:
            providers: Ways the client may connect: ``"gmail"``,
                ``"outlook"``, ``"smtp_imap"`` and/or ``"vendor"``.
            max_mailboxes: How many mailboxes the link may connect, 1 to 500.
            label: A name for the link.
            expires_in_days: How long the link stays open, 1 to 90
                (default 7).
            tag_ids: Tag ids applied to each connected mailbox (at most 20).
            warmup: Start warmup on each connected mailbox.
            options: Per-request overrides.
        """
        return self._post(
            "/emails/client-links",
            cast_to=ClientConnectLinkCreated,
            body=_client_link_body(
                providers=providers,
                max_mailboxes=max_mailboxes,
                label=label,
                expires_in_days=expires_in_days,
                tag_ids=tag_ids,
                warmup=warmup,
            ),
            options=options,
        )

    def list_client_links(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[ClientConnectLink]:
        """List the workspace's client connect links (auto-paginating).

        Requires the ``READ_EMAILS`` permission.

        Args:
            limit: Links per page, 1 to 100 (default 50).
            cursor: Opaque pagination cursor from a previous page.
            options: Per-request overrides.
        """
        return self._get_api_list(
            "/emails/client-links",
            model=ClientConnectLink,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    def list_client_link_uses(
        self, link_id: str, *, options: RequestOptions | None = None
    ) -> ClientConnectLinkUses:
        """List the mailboxes a client connect link connected.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get(
            f"/emails/client-links/{link_id}/uses",
            cast_to=ClientConnectLinkUses,
            options=options,
        )

    def revoke_client_link(
        self, link_id: str, *, options: RequestOptions | None = None
    ) -> ClientConnectLink:
        """Revoke a client connect link.

        A repeat returns the already revoked link, so a retry is safe.
        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._post(
            f"/emails/client-links/{link_id}/revoke",
            cast_to=ClientConnectLink,
            options=options,
        )

    # -- warmup filter tag -------------------------------------------------

    def warmup_filter_tag(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> WarmupFilterTag:
        """Read the code appended to warmup mail this mailbox receives.

        ``tag`` is ``None`` when the filter tag is off. Requires the
        ``READ_EMAILS`` permission.
        """
        return self._get(
            f"/emails/{email_id}/warmup-filter-tag",
            cast_to=WarmupFilterTag,
            options=options,
        )

    def set_warmup_filter_tag(
        self,
        email_id: str,
        *,
        tag: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> WarmupFilterTag:
        """Turn the warmup filter tag on, with a chosen or a new random code.

        Without *tag* each call issues a new random code; pass
        ``options={"idempotency_key": ...}`` so a retry returns the first one
        (it is sent as the ``Idempotency-Key`` header on this ``PUT``).
        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_id: The account id.
            tag: The code to use: 6 to 40 letters, digits, spaces, hyphens or
                underscores, and not a word that describes the mail as
                warmup, automated or a test (``invalid_filter_tag``).
            options: Per-request overrides.
        """
        return self._put(
            f"/emails/{email_id}/warmup-filter-tag",
            cast_to=WarmupFilterTag,
            body=drop_not_given({"tag": tag}),
            options=_put_idempotency(options),
        )

    def clear_warmup_filter_tag(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> WarmupFilterTag:
        """Turn the warmup filter tag off (``tag`` reads ``None``).

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._delete(
            f"/emails/{email_id}/warmup-filter-tag",
            cast_to=WarmupFilterTag,
            options=options,
        )

    # -- bulk update and sign-in -------------------------------------------

    def bulk_update(
        self,
        *,
        email_ids: Sequence[str],
        name: NotGivenOr[str] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        reply_to: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_limit: NotGivenOr[int] = NOT_GIVEN,
        min_wait_time: NotGivenOr[int] = NOT_GIVEN,
        signature_plain: NotGivenOr[str] = NOT_GIVEN,
        signature_html: NotGivenOr[str] = NOT_GIVEN,
        signature_sync: NotGivenOr[bool] = NOT_GIVEN,
        signature_code: NotGivenOr[bool] = NOT_GIVEN,
        save_to_sent: NotGivenOr[bool] = NOT_GIVEN,
        warmup: NotGivenOr[bool] = NOT_GIVEN,
        warmup_base: NotGivenOr[int] = NOT_GIVEN,
        warmup_max: NotGivenOr[int] = NOT_GIVEN,
        warmup_increase: NotGivenOr[int] = NOT_GIVEN,
        warmup_reply_rate: NotGivenOr[int] = NOT_GIVEN,
        warmup_tag: NotGivenOr[str] = NOT_GIVEN,
        warmup_start_time: NotGivenOr[str] = NOT_GIVEN,
        warmup_end_time: NotGivenOr[str] = NOT_GIVEN,
        warmup_days: NotGivenOr[int] = NOT_GIVEN,
        warmup_volume_mode: NotGivenOr[str] = NOT_GIVEN,
        send_as_email: NotGivenOr[str] = NOT_GIVEN,
        test_mode: NotGivenOr[str] = NOT_GIVEN,
        test_send_enabled: NotGivenOr[bool] = NOT_GIVEN,
        test_receive_enabled: NotGivenOr[bool] = NOT_GIVEN,
        shared_daily_limit: NotGivenOr[int] = NOT_GIVEN,
        rolling_recipient_limit: NotGivenOr[int] = NOT_GIVEN,
        send_recovery_resolution: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        warmup_placement: NotGivenOr[str] = NOT_GIVEN,
        warmup_folder: NotGivenOr[str] = NOT_GIVEN,
        warmup_retention_days: NotGivenOr[int] = NOT_GIVEN,
        relay_folder_moves: NotGivenOr[bool] = NOT_GIVEN,
        external_warmup: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Apply one :meth:`update` to many mailboxes.

        Takes the same settings as :meth:`update`; only the ones you pass
        change. The body states values, not deltas, so a retry converges on
        the same settings. Answers a result per mailbox, so one failure does
        not stop the rest.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_ids: The mailboxes to update (1 to 500).
        """
        return self._post(
            "/emails/bulk/update",
            cast_to=BulkMailboxResponse,
            body={
                "email_ids": list(email_ids),
                "changes": _update_body(
                    name=name,
                    status=status,
                    reply_to=reply_to,
                    timezone=timezone,
                    tags=tags,
                    campaign_limit=campaign_limit,
                    min_wait_time=min_wait_time,
                    signature_plain=signature_plain,
                    signature_html=signature_html,
                    signature_sync=signature_sync,
                    signature_code=signature_code,
                    save_to_sent=save_to_sent,
                    warmup=warmup,
                    warmup_base=warmup_base,
                    warmup_max=warmup_max,
                    warmup_increase=warmup_increase,
                    warmup_reply_rate=warmup_reply_rate,
                    warmup_tag=warmup_tag,
                    warmup_start_time=warmup_start_time,
                    warmup_end_time=warmup_end_time,
                    warmup_days=warmup_days,
                    warmup_volume_mode=warmup_volume_mode,
                    send_as_email=send_as_email,
                    test_mode=test_mode,
                    test_send_enabled=test_send_enabled,
                    test_receive_enabled=test_receive_enabled,
                    shared_daily_limit=shared_daily_limit,
                    rolling_recipient_limit=rolling_recipient_limit,
                    send_recovery_resolution=send_recovery_resolution,
                    warmup_placement=warmup_placement,
                    warmup_folder=warmup_folder,
                    warmup_retention_days=warmup_retention_days,
                    relay_folder_moves=relay_folder_moves,
                    external_warmup=external_warmup,
                ),
            },
            options=options,
        )

    def signin(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> MailboxSignin:
        """Report how a mailbox signs in and the switches that can succeed for it.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get(
            f"/emails/{email_id}/signin", cast_to=MailboxSignin, options=options
        )

    def graphkit_connection(
        self, *, options: RequestOptions | None = None
    ) -> GraphKitConnection:
        """Report the workspace's GraphKit connection and what you may link.

        Requires the ``GRAPHKIT`` or ``INTEGRATIONS`` permission. A key held to
        some mailboxes is refused.
        """
        return self._get(
            "/graphkit/connection", cast_to=GraphKitConnection, options=options
        )

    # -- mailbox imports ---------------------------------------------------

    def preview_import(
        self,
        *,
        file: NotGivenOr[bytes] = NOT_GIVEN,
        filename: str = "mailboxes.csv",
        content_type: str = "text/csv",
        text: NotGivenOr[str] = NOT_GIVEN,
        mapping: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        import_options: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImportPreview:
        """Show what importing a mailbox file would do, without doing any of it.

        Send a CSV or spreadsheet as ``file`` (up to 10 MB), or a pasted list
        as ``text``. The answer maps the columns, checks every row and domain,
        and names the issues to fix first.

        Requires the ``CONNECT_EMAILS`` permission. A key held to some
        mailboxes is refused.

        Args:
            file: The raw file bytes.
            filename: The filename (its extension selects the parser).
            content_type: The file's MIME type.
            text: A pasted list, used when no ``file`` is given.
            mapping: Column index (as a string) to field, overriding the guess.
            import_options: ``has_header``, ``shared_password``,
                ``on_existing``, ``save_mapping``, ``settings`` (tag ids,
                limits, warmup, reply-to, signature, timezone),
                ``tracking_domains`` and ``redirects``. ``settings`` takes
                ``warmup_days`` for new mailboxes; set
                ``update_existing_warmup_days`` to apply it to connected ones
                too, which also needs the ``WRITE_EMAILS`` permission.
        """
        return self._client.request(
            cast_to=MailboxImportPreview,
            method="POST",
            path="/emails/imports/preview",
            files=_import_parts(
                file=file,
                filename=filename,
                content_type=content_type,
                text=text,
                mapping=mapping,
                import_options=import_options,
            ),
            options=options,
        )

    def create_import(
        self,
        *,
        file: NotGivenOr[bytes] = NOT_GIVEN,
        filename: str = "mailboxes.csv",
        content_type: str = "text/csv",
        text: NotGivenOr[str] = NOT_GIVEN,
        mapping: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        import_options: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImport:
        """Import mailboxes from a file or pasted list in the background.

        Takes the same arguments as :meth:`preview_import`. Follow progress
        with :meth:`retrieve_import` or the ``MAILBOX_IMPORT_PROGRESS`` gateway
        event. The upload is multipart, so the SDK does not resend it after a
        failure; a repeated import finds the first one's mailboxes connected
        and updates them.

        Requires the ``CONNECT_EMAILS`` permission. A key held to some
        mailboxes is refused.
        """
        return self._client.request(
            cast_to=MailboxImport,
            method="POST",
            path="/emails/imports",
            files=_import_parts(
                file=file,
                filename=filename,
                content_type=content_type,
                text=text,
                mapping=mapping,
                import_options=import_options,
            ),
            options=options,
        )

    def list_imports(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[MailboxImport]:
        """List mailbox imports, newest first (auto-paginating).

        Requires the ``WRITE_EMAILS`` permission. A key held to some mailboxes
        is refused.

        Args:
            limit: Imports per page, up to 100.
            cursor: Opaque pagination cursor from a previous page.
        """
        return self._get_api_list(
            "/emails/imports",
            model=MailboxImport,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    def retrieve_import(
        self, import_id: str, *, options: RequestOptions | None = None
    ) -> MailboxImport:
        """Retrieve one mailbox import and its progress.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get(
            f"/emails/imports/{import_id}", cast_to=MailboxImport, options=options
        )

    def list_import_rows(
        self,
        import_id: str,
        *,
        status: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        cause: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[MailboxImportRow]:
        """List an import's rows (auto-paginating).

        Requires the ``WRITE_EMAILS`` permission. A key held to some mailboxes
        is refused.

        Args:
            status: Only rows in these states (``queued``, ``running``,
                ``connected``, ``updated``, ``skipped``, ``failed``,
                ``needs_signin``, ``cancelled``).
            cause: Only rows that failed for this cause.
            limit: Rows per page, up to 200.
            cursor: Opaque pagination cursor from a previous page.
        """
        return self._get_api_list(
            f"/emails/imports/{import_id}/rows",
            model=MailboxImportRow,
            query={
                "status": ",".join(status) if is_given(status) else status,
                "cause": cause,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    def fix_import_row(
        self,
        import_id: str,
        line: int,
        *,
        password: NotGivenOr[str] = NOT_GIVEN,
        app_password: NotGivenOr[str] = NOT_GIVEN,
        username: NotGivenOr[str] = NOT_GIVEN,
        smtp: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        imap: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImportRow:
        """Correct one failed row and queue it again.

        A row that already connected is refused, so a retry is safe.

        Requires the ``CONNECT_EMAILS`` permission.

        Args:
            line: The row's ``line`` number.
            smtp: ``host``, ``port``, ``security``, ``username`` and
                ``password`` for the SMTP leg; omitted keys keep their value.
            imap: The same for the IMAP leg.
        """
        return self._patch(
            f"/emails/imports/{import_id}/rows/{line}",
            cast_to=MailboxImportRow,
            body=drop_not_given(
                {
                    "password": password,
                    "app_password": app_password,
                    "username": username,
                    "smtp": smtp,
                    "imap": imap,
                }
            ),
            options=options,
        )

    def retry_import(
        self,
        import_id: str,
        *,
        cause: NotGivenOr[str] = NOT_GIVEN,
        lines: NotGivenOr[Sequence[int]] = NOT_GIVEN,
        password: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImport:
        """Queue an import's failed rows again.

        Only failed rows are requeued, so repeating the call cannot connect
        anything twice. Requires the ``WRITE_EMAILS`` permission, and
        ``CONNECT_EMAILS`` as well when you pass a ``password``.

        Args:
            cause: Only rows that failed for this cause.
            lines: Only these rows.
            password: A new password for the retried rows.
        """
        return self._post(
            f"/emails/imports/{import_id}/retry",
            cast_to=MailboxImport,
            body=drop_not_given({"cause": cause, "lines": lines, "password": password}),
            options=options,
        )

    def cancel_import(
        self, import_id: str, *, options: RequestOptions | None = None
    ) -> MailboxImport:
        """Stop an import; rows not yet worked are cancelled.

        Cancelling twice is a no-op. Requires the ``WRITE_EMAILS`` permission.
        """
        return self._post(
            f"/emails/imports/{import_id}/cancel",
            cast_to=MailboxImport,
            options=options,
        )

    def dismiss_import(
        self, import_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Hide an import from the recent list, stopping it first if it still runs.

        A repeat changes nothing. Requires the ``WRITE_EMAILS`` permission.
        """
        self._post(
            f"/emails/imports/{import_id}/dismiss",
            cast_to=type(None),
            options=options,
        )

    # -- administrator grants ----------------------------------------------

    def grant_config(
        self, *, options: RequestOptions | None = None
    ) -> MailboxGrantConfig:
        """Report whether this server takes Google and Microsoft administrator grants.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get(
            "/emails/grants/config", cast_to=MailboxGrantConfig, options=options
        )

    def list_grants(
        self, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[MailboxGrant]:
        """List the workspace's administrator grants.

        Requires the ``READ_EMAILS`` permission. A key held to some mailboxes
        is refused.
        """
        return self._get_api_list("/emails/grants", model=MailboxGrant, options=options)

    def signin_migration(
        self, *, options: RequestOptions | None = None
    ) -> SigninMigrations:
        """List the mailboxes still on the per-mailbox Google sign-in, by domain.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get(
            "/emails/grants/migration", cast_to=SigninMigrations, options=options
        )

    def start_google_grant(
        self,
        *,
        domain: str,
        admin_email: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> GoogleGrantStart:
        """Start proving control of a Google Workspace domain.

        Requires the ``CONNECT_EMAILS`` permission. Refused on a Partnership
        plan workspace.
        """
        return self._post(
            "/emails/grants/google/start",
            cast_to=GoogleGrantStart,
            body=drop_not_given({"domain": domain, "admin_email": admin_email}),
            options=options,
        )

    def finish_google_grant(
        self,
        *,
        domain: NotGivenOr[str] = NOT_GIVEN,
        admin_email: NotGivenOr[str] = NOT_GIVEN,
        state: NotGivenOr[str] = NOT_GIVEN,
        code: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxGrant:
        """Record a Google Workspace grant once the domain is proven.

        Pass ``state`` and ``code`` after an administrator sign-in, or
        ``domain`` (and ``admin_email``) once the DNS record is in place. A
        sign-in state is single-use; repeating a DNS finish re-verifies the
        same grant.

        Requires the ``CONNECT_EMAILS`` permission.
        """
        return self._post(
            "/emails/grants/google/finish",
            cast_to=MailboxGrant,
            body=drop_not_given(
                {
                    "state": state,
                    "code": code,
                    "domain": domain,
                    "admin_email": admin_email,
                }
            ),
            options=options,
        )

    def create_microsoft_consent_link(
        self, *, domain: str, options: RequestOptions | None = None
    ) -> MicrosoftConsentLink:
        """Create the link a Microsoft 365 administrator opens to consent.

        ``consented`` is ``True`` and no link is returned when the tenant
        already consented. Requires the ``CONNECT_EMAILS`` permission. Refused
        on a Partnership plan workspace.
        """
        return self._post(
            "/emails/grants/microsoft/consent-links",
            cast_to=MicrosoftConsentLink,
            body={"domain": domain},
            options=options,
        )

    def retrieve_grant(
        self, grant_id: str, *, options: RequestOptions | None = None
    ) -> MailboxGrant:
        """Retrieve one administrator grant.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get(
            f"/emails/grants/{grant_id}", cast_to=MailboxGrant, options=options
        )

    def check_grant(
        self, grant_id: str, *, options: RequestOptions | None = None
    ) -> MailboxGrant:
        """Check that a grant still works, and record the result.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._post(
            f"/emails/grants/{grant_id}/check", cast_to=MailboxGrant, options=options
        )

    def delete_grant(
        self, grant_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove an administrator grant.

        Requires the ``WRITE_EMAILS`` permission.
        """
        self._delete(f"/emails/grants/{grant_id}", cast_to=type(None), options=options)

    def list_grant_users(
        self, grant_id: str, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[GrantDirectoryUser]:
        """List the accounts in a granted domain or tenant.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get_api_list(
            f"/emails/grants/{grant_id}/users",
            model=GrantDirectoryUser,
            options=options,
        )

    def connect_grant_users(
        self,
        grant_id: str,
        *,
        user_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        connect_all: NotGivenOr[bool] = NOT_GIVEN,
        import_options: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImport:
        """Connect accounts from a grant as a background import.

        Requires the ``CONNECT_EMAILS`` permission. Refused on a Partnership
        plan workspace.

        Args:
            user_ids: The :class:`GrantDirectoryUser` ids to connect.
            connect_all: Connect every enabled account not yet connected (sent
                as ``all``).
            import_options: The import options, as on :meth:`preview_import`.
        """
        return self._post(
            f"/emails/grants/{grant_id}/connect",
            cast_to=MailboxImport,
            body=drop_not_given(
                {"user_ids": user_ids, "all": connect_all, "options": import_options}
            ),
            options=options,
        )

    # -- sending domains ---------------------------------------------------

    def list_sending_domains(
        self, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[SendingDomain]:
        """List the domains the workspace sends from, with tracking and redirect state.

        Requires the ``READ_EMAILS`` permission. A key held to some mailboxes
        is refused.
        """
        return self._get_api_list(
            "/emails/domains", model=SendingDomain, options=options
        )

    def bulk_domain_setup(
        self,
        *,
        domains: Sequence[str],
        tracking_label: NotGivenOr[str] = NOT_GIVEN,
        redirect_url: NotGivenOr[str] = NOT_GIVEN,
        tracking_hosts: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        redirect_urls: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        served_by: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> DomainSetupResults:
        """Set a tracking subdomain and a root redirect on up to 100 domains.

        Each domain goes through its vendor when the vendor's API can, else
        with DNS you add. Every row reports its own outcome, and each setting
        is set, not added, so a retry is safe.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            tracking_label: Sets ``<label>.<domain>`` as each domain's tracking host.
            redirect_url: Sends each domain's root to this website.
            tracking_hosts: Per-domain tracking hosts, overriding the label.
            redirect_urls: Per-domain redirect targets, overriding the URL.
            served_by: ``instance`` or ``cloud``; omit to keep each domain's choice.
        """
        return self._post(
            "/emails/domains/bulk",
            cast_to=DomainSetupResults,
            body=drop_not_given(
                {
                    "domains": list(domains),
                    "tracking_label": tracking_label,
                    "redirect_url": redirect_url,
                    "tracking_hosts": tracking_hosts,
                    "redirect_urls": redirect_urls,
                    "served_by": served_by,
                }
            ),
            options=options,
        )

    def tracking_suggestion(
        self, domain: str, *, options: RequestOptions | None = None
    ) -> TrackingSuggestion:
        """Suggest the tracking host for one of the workspace's sending domains.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get(
            f"/emails/domains/{domain}/tracking-suggestion",
            cast_to=TrackingSuggestion,
            options=options,
        )

    def set_domain_tracking(
        self, domain: str, *, host: str, options: RequestOptions | None = None
    ) -> DomainTrackingResult:
        """Use one tracking host for every mailbox on a domain.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._put(
            f"/emails/domains/{domain}/tracking",
            cast_to=DomainTrackingResult,
            body={"host": host},
            options=options,
        )

    def set_domain_vendor_tracking(
        self, domain: str, *, host: str, options: RequestOptions | None = None
    ) -> DomainTrackingResult:
        """Have the domain's inbox vendor write the tracking CNAME, then use the host.

        The record is upserted and the host set, so a retry is safe.
        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._post(
            f"/emails/domains/{domain}/vendor-tracking",
            cast_to=DomainTrackingResult,
            body={"host": host},
            options=options,
        )

    def set_domain_redirect(
        self,
        domain: str,
        *,
        target_url: str,
        include_www: NotGivenOr[bool] = NOT_GIVEN,
        served_by: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> DomainRedirect:
        """Send a sending domain's bare root to a website.

        Idempotent: the domain keeps its verification record.
        Requires the ``WRITE_EMAILS`` permission.

        Args:
            target_url: Where visitors go.
            include_www: Redirect ``www.`` as well (the server's default is ``True``).
            served_by: ``instance`` or ``cloud``; omit to keep the current choice.
        """
        return self._put(
            f"/emails/domains/{domain}/redirect",
            cast_to=DomainRedirect,
            body=drop_not_given(
                {
                    "target_url": target_url,
                    "include_www": include_www,
                    "served_by": served_by,
                }
            ),
            options=options,
        )

    def verify_domain_redirect(
        self, domain: str, *, options: RequestOptions | None = None
    ) -> DomainRedirect:
        """Check a domain's redirect records and reach again.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._post(
            f"/emails/domains/{domain}/redirect/verify",
            cast_to=DomainRedirect,
            options=options,
        )

    def verify_redirect_website(
        self, domain: str, *, target_url: str, options: RequestOptions | None = None
    ) -> RedirectWebsite:
        """Prove the redirect target's website belongs to the workspace.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._post(
            f"/emails/domains/{domain}/redirect/website",
            cast_to=RedirectWebsite,
            body={"target_url": target_url},
            options=options,
        )

    def delete_domain_redirect(
        self, domain: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove a domain's redirect.

        Requires the ``WRITE_EMAILS`` permission.
        """
        self._delete(
            f"/emails/domains/{domain}/redirect", cast_to=type(None), options=options
        )

    def set_domain_vendor_forwarding(
        self, domain: str, *, url: str, options: RequestOptions | None = None
    ) -> VendorDomainLink:
        """Have the inbox vendor holding the domain forward its root.

        An empty ``url`` removes the forwarding where the vendor allows.
        Idempotent. Requires the ``WRITE_EMAILS`` permission.
        """
        return self._put(
            f"/emails/domains/{domain}/vendor-forwarding",
            cast_to=VendorDomainLink,
            body={"url": url},
            options=options,
        )

    # -- inbox vendors -----------------------------------------------------

    def vendor_catalog(
        self, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[MailboxVendor]:
        """List the supported inbox vendors and what connecting each asks for.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get_api_list(
            "/emails/vendors/catalog", model=MailboxVendor, options=options
        )

    def list_vendors(
        self, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[VendorConnection]:
        """List the workspace's saved inbox vendor accounts.

        Requires the ``WRITE_EMAILS`` permission. A key held to some mailboxes
        is refused.
        """
        return self._get_api_list(
            "/emails/vendors", model=VendorConnection, options=options
        )

    def create_vendor(
        self,
        *,
        vendor: str,
        fields: Mapping[str, str],
        label: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorConnection:
        """Save an inbox vendor account after verifying its key.

        Requires the ``CONNECT_EMAILS`` permission.

        Args:
            vendor: A catalog ``id`` (see :meth:`vendor_catalog`).
            fields: The credential fields the catalog entry asks for, by ``key``.
            label: A name for the account.
        """
        return self._post(
            "/emails/vendors",
            cast_to=VendorConnection,
            body=drop_not_given({"vendor": vendor, "label": label, "fields": fields}),
            options=options,
        )

    def update_vendor(
        self,
        connection_id: str,
        *,
        label: NotGivenOr[str] = NOT_GIVEN,
        fields: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorConnection:
        """Rename a vendor account, or replace its key after verifying it.

        Requires the ``CONNECT_EMAILS`` permission.
        """
        return self._patch(
            f"/emails/vendors/{connection_id}",
            cast_to=VendorConnection,
            body=drop_not_given({"label": label, "fields": fields}),
            options=options,
        )

    def delete_vendor(
        self, connection_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove a saved vendor account.

        Requires the ``WRITE_EMAILS`` permission.
        """
        self._delete(
            f"/emails/vendors/{connection_id}", cast_to=type(None), options=options
        )

    def list_vendor_mailboxes(
        self,
        connection_id: str,
        *,
        offset: NotGivenOr[int] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorMailboxPage:
        """List the mailboxes on a vendor account.

        Pass ``offset``, ``limit`` or ``status`` for one page with counts and
        ``next_offset``; without them every mailbox comes back at once.

        Requires the ``WRITE_EMAILS`` permission. A key held to some mailboxes
        is refused.

        Args:
            offset: Mailboxes to skip.
            limit: Mailboxes per page, 1 to 500 (default 50).
            status: ``"active"`` for active mailboxes only.
        """
        return self._get(
            f"/emails/vendors/{connection_id}/mailboxes",
            cast_to=VendorMailboxPage,
            query={"offset": offset, "limit": limit, "status": status},
            options=options,
        )

    def import_vendor_mailboxes(
        self,
        connection_id: str,
        *,
        mailbox_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        connect_all: NotGivenOr[bool] = NOT_GIVEN,
        all_non_admin: NotGivenOr[bool] = NOT_GIVEN,
        new_only: NotGivenOr[bool] = NOT_GIVEN,
        import_options: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImport:
        """Import picked vendor mailboxes in the background.

        Each password is read from the vendor as its row is worked. Repeating
        the call updates what the first one connected.

        Requires the ``WRITE_EMAILS`` permission, and ``CONNECT_EMAILS`` when
        ``import_options`` carries a password.

        Args:
            mailbox_ids: The :class:`VendorMailbox` ids to import.
            connect_all: Import every mailbox (sent as ``all``).
            all_non_admin: Import every mailbox but the admin ones.
            new_only: Leave out mailboxes already connected.
            import_options: The import options, as on :meth:`preview_import`.
        """
        return self._post(
            f"/emails/vendors/{connection_id}/import",
            cast_to=MailboxImport,
            body=drop_not_given(
                {
                    "mailbox_ids": mailbox_ids,
                    "all": connect_all,
                    "all_non_admin": all_non_admin,
                    "new_only": new_only,
                    "options": import_options,
                }
            ),
            options=options,
        )

    def reconnect_vendor_mailboxes(
        self,
        connection_id: str,
        *,
        email_account_id: NotGivenOr[str] = NOT_GIVEN,
        email_account_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorReconnect:
        """Have the vendor sign in again as its Google mailboxes, renewing each in place.

        Pass one ``email_account_id`` or several ``email_account_ids`` (not
        both); with neither, every mailbox of the connection is reconnected.
        Follow it with :meth:`vendor_reconnect_status`.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._post(
            f"/emails/vendors/{connection_id}/reconnect",
            cast_to=VendorReconnect,
            body=drop_not_given(
                {
                    "email_account_id": email_account_id,
                    "email_account_ids": email_account_ids,
                }
            ),
            options=options,
        )

    def vendor_reconnect_status(
        self, connection_id: str, *, options: RequestOptions | None = None
    ) -> VendorReconnect:
        """Report where the last vendor reconnect stands, mailbox by mailbox.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._get(
            f"/emails/vendors/{connection_id}/reconnect",
            cast_to=VendorReconnect,
            options=options,
        )

    def set_vendor_auto_add(
        self,
        connection_id: str,
        *,
        enabled: bool,
        options: RequestOptions | None = None,
    ) -> VendorConnection:
        """Turn on or off connecting new vendor mailboxes as they appear.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return self._put(
            f"/emails/vendors/{connection_id}/auto-add",
            cast_to=VendorConnection,
            body={"enabled": enabled},
            options=options,
        )

    def prepare_graphkit_vendor_link(
        self, *, workspace_id: str, options: RequestOptions | None = None
    ) -> GraphKitPreparedLink:
        """Prepare a link to a GraphKit workspace's mailboxes.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            workspace_id: The GraphKit workspace to link.
        """
        return self._post(
            "/emails/vendors/graphkit/link/prepare",
            cast_to=GraphKitPreparedLink,
            body={"workspace_id": workspace_id},
            options=options,
        )

    def complete_graphkit_vendor_link(
        self,
        *,
        session_id: str,
        mailbox_link_account: NotGivenOr[str] = NOT_GIVEN,
        auto_add: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorConnection:
        """Finish a prepared GraphKit mailbox link and save it as a vendor account.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            session_id: The prepared link's ``session_id``.
            mailbox_link_account: The GraphKit mailbox link account id.
            auto_add: Whether a new connection also imports non-admin addresses
                added later (the server defaults to ``True``). A repeat keeps
                the saved setting.
        """
        return self._post(
            "/emails/vendors/graphkit/link/complete",
            cast_to=VendorConnection,
            body=drop_not_given(
                {
                    "session_id": session_id,
                    "mailbox_link_account": mailbox_link_account,
                    "auto_add": auto_add,
                }
            ),
            options=options,
        )


class AsyncEmails(AsyncAPIResource):
    """Asynchronous ``emails`` resource."""

    def list(
        self,
        *,
        q: NotGivenOr[str] = NOT_GIVEN,
        tag: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[EmailAccount]:
        """List connected email accounts (auto-paginating).

        Requires the ``READ_EMAILS`` permission. With only ``READ_UNIBOX`` the
        rows carry each mailbox's identity, signature, status and tags, and
        its settings read ``None``.

        Args:
            q: Search string matched against the address and display name.
            tag: Restrict to accounts carrying this tag.
            limit: Maximum number of accounts per page.
            cursor: Opaque pagination cursor from a previous page.
            options: Per-request overrides.
        """
        return self._get_api_list(
            "/emails",
            model=EmailAccount,
            query={"q": q, "tag": tag, "limit": limit, "cursor": cursor},
            options=options,
        )

    def list_partner_mailboxes(
        self, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[PartnerMailboxEnablement]:
        """List each mailbox's enablement in a workspace a partner manages.

        Read-only; the partner sets it. Empty for any other workspace. The
        list is not paginated; it is returned as a single page. Requires the
        ``READ_EMAILS`` permission.
        """
        return self._get_api_list(
            "/emails/partner", model=PartnerMailboxEnablement, options=options
        )

    async def retrieve(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Retrieve a single email account by id."""
        return await self._get(
            f"/emails/{email_id}", cast_to=EmailAccount, options=options
        )

    async def update(
        self,
        email_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        reply_to: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_limit: NotGivenOr[int] = NOT_GIVEN,
        min_wait_time: NotGivenOr[int] = NOT_GIVEN,
        signature_plain: NotGivenOr[str] = NOT_GIVEN,
        signature_html: NotGivenOr[str] = NOT_GIVEN,
        signature_sync: NotGivenOr[bool] = NOT_GIVEN,
        signature_code: NotGivenOr[bool] = NOT_GIVEN,
        save_to_sent: NotGivenOr[bool] = NOT_GIVEN,
        warmup: NotGivenOr[bool] = NOT_GIVEN,
        warmup_base: NotGivenOr[int] = NOT_GIVEN,
        warmup_max: NotGivenOr[int] = NOT_GIVEN,
        warmup_increase: NotGivenOr[int] = NOT_GIVEN,
        warmup_reply_rate: NotGivenOr[int] = NOT_GIVEN,
        warmup_tag: NotGivenOr[str] = NOT_GIVEN,
        warmup_start_time: NotGivenOr[str] = NOT_GIVEN,
        warmup_end_time: NotGivenOr[str] = NOT_GIVEN,
        warmup_days: NotGivenOr[int] = NOT_GIVEN,
        warmup_volume_mode: NotGivenOr[str] = NOT_GIVEN,
        send_as_email: NotGivenOr[str] = NOT_GIVEN,
        test_mode: NotGivenOr[str] = NOT_GIVEN,
        test_send_enabled: NotGivenOr[bool] = NOT_GIVEN,
        test_receive_enabled: NotGivenOr[bool] = NOT_GIVEN,
        shared_daily_limit: NotGivenOr[int] = NOT_GIVEN,
        rolling_recipient_limit: NotGivenOr[int] = NOT_GIVEN,
        send_recovery_resolution: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        warmup_placement: NotGivenOr[str] = NOT_GIVEN,
        warmup_folder: NotGivenOr[str] = NOT_GIVEN,
        warmup_retention_days: NotGivenOr[int] = NOT_GIVEN,
        relay_folder_moves: NotGivenOr[bool] = NOT_GIVEN,
        external_warmup: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> EmailAccount:
        """Update an account's settings.

        Args:
            email_id: The account id.
            name: A new display name.
            status: ``"active"``, ``"inactive"``, or ``"revoked"``.
            reply_to: A ``Reply-To`` address for sends from this mailbox.
            timezone: An IANA timezone (e.g. ``"America/New_York"``).
            tags: Replacement list of tags.
            campaign_limit: Max campaign emails per day from this mailbox.
            min_wait_time: Minimum minutes between sends.
            signature_plain: Plain-text signature.
            signature_html: HTML signature.
            signature_sync: Keep the signature in sync with the provider.
            signature_code: Treat the HTML signature as raw code.
            save_to_sent: Copy sends from this mailbox into its Sent folder.
            warmup: Enable or disable warmup.
            warmup_base: Warmup emails per day at the start of the ramp.
                Changing it switches the mailbox to ``"manual"`` volume unless
                ``warmup_volume_mode`` is sent too.
            warmup_max: Warmup emails per day at the top of the ramp. Changing
                it switches the mailbox to ``"manual"`` volume unless
                ``warmup_volume_mode`` is sent too.
            warmup_increase: Daily ramp increment. Changing it switches the
                mailbox to ``"manual"`` volume unless ``warmup_volume_mode``
                is sent too.
            warmup_reply_rate: Target warmup reply rate, as a percentage.
            warmup_tag: The warmup pool tag.
            warmup_start_time: Daily warmup window start (``"HH:MM"``).
            warmup_end_time: Daily warmup window end (``"HH:MM"``).
            warmup_days: The weekdays warmup sends on, as a Monday-first bitmask:
                ``31`` is Monday to Friday, ``127`` every day and ``0`` follows
                the sending plan.
            warmup_volume_mode: ``"auto"`` writes the recommended ramp and,
                while a live campaign uses the mailbox, gives the campaign the
                send slots it needs; ``"manual"`` applies ``warmup_base``,
                ``warmup_increase`` and ``warmup_max`` as set.
            send_as_email: The verified provider alias to send from (see
                :meth:`identity`). An empty string clears it back to the
                mailbox's own address.
            test_mode: ``"legacy"``, ``"diagnostic"`` or ``"off"``.
            test_send_enabled: Allow this mailbox to send test mail.
            test_receive_enabled: Allow this mailbox to receive test mail.
            shared_daily_limit: A daily cap shared across campaigns.
            rolling_recipient_limit: A rolling cap on distinct recipients.
            send_recovery_resolution: Resolves a send safety hold with
                evidence: ``{"held_task_id", "held_reason", "evidence_type"}``
                plus optional ``message_id``, ``provider_msg_id``,
                ``thread_id``, ``evidence_task_id`` and
                ``confirmation_reference``.
            warmup_placement: Where warmup mail lands: ``"folder"``,
                ``"inbox"`` or ``"archive"``.
            warmup_folder: The destination for ``"folder"`` placement. An
                empty string goes back to the instance default.
            warmup_retention_days: How long warmup mail is kept in the
                mailbox; ``0`` goes back to the instance setting.
            relay_folder_moves: Move filed conversations in the mailbox too.
            external_warmup: Mark the mailbox as warmed by another service. Only
                the Advisor reads it; Warmbly warmup is not changed.
            options: Per-request overrides.
        """
        return await self._patch(
            f"/emails/{email_id}",
            cast_to=EmailAccount,
            body=_update_body(
                name=name,
                status=status,
                reply_to=reply_to,
                timezone=timezone,
                tags=tags,
                campaign_limit=campaign_limit,
                min_wait_time=min_wait_time,
                signature_plain=signature_plain,
                signature_html=signature_html,
                signature_sync=signature_sync,
                signature_code=signature_code,
                save_to_sent=save_to_sent,
                warmup=warmup,
                warmup_base=warmup_base,
                warmup_max=warmup_max,
                warmup_increase=warmup_increase,
                warmup_reply_rate=warmup_reply_rate,
                warmup_tag=warmup_tag,
                warmup_start_time=warmup_start_time,
                warmup_end_time=warmup_end_time,
                warmup_days=warmup_days,
                warmup_volume_mode=warmup_volume_mode,
                send_as_email=send_as_email,
                test_mode=test_mode,
                test_send_enabled=test_send_enabled,
                test_receive_enabled=test_receive_enabled,
                shared_daily_limit=shared_daily_limit,
                rolling_recipient_limit=rolling_recipient_limit,
                send_recovery_resolution=send_recovery_resolution,
                warmup_placement=warmup_placement,
                warmup_folder=warmup_folder,
                warmup_retention_days=warmup_retention_days,
                relay_folder_moves=relay_folder_moves,
                external_warmup=external_warmup,
            ),
            options=options,
        )

    async def delete(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccountDeleted:
        """Disconnect and delete an email account."""
        return await self._delete(
            f"/emails/{email_id}", cast_to=EmailAccountDeleted, options=options
        )

    async def bulk_tag(
        self,
        *,
        email_ids: Sequence[str],
        add_tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        remove_tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkTagResult:
        """Add and/or remove tags across many mailboxes at once.

        Set semantics, so the call is naturally idempotent.

        Args:
            email_ids: The mailboxes to update (max 1000).
            add_tags: Tags to add (max 100).
            remove_tags: Tags to remove (max 100).
        """
        return await self._patch(
            "/emails/tags",
            cast_to=BulkTagResult,
            body=drop_not_given(
                {
                    "email_ids": list(email_ids),
                    "add_tags": add_tags,
                    "remove_tags": remove_tags,
                }
            ),
            options=options,
        )

    async def track(
        self,
        email_id: str,
        *,
        domain: str,
        options: RequestOptions | None = None,
    ) -> TrackingDomainStatus:
        """Set the custom open/click tracking domain for an account.

        Args:
            email_id: The account id.
            domain: The custom tracking domain. Pass an empty string to clear
                it and fall back to the shared domain.
        """
        return await self._patch(
            f"/emails/{email_id}/track",
            cast_to=TrackingDomainStatus,
            query={"domain": domain},
            options=options,
        )

    async def warmup_start(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Start warmup for an account."""
        return await self._post(
            f"/emails/{email_id}/warmup/start", cast_to=EmailAccount, options=options
        )

    async def warmup_pause(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Pause warmup for an account."""
        return await self._post(
            f"/emails/{email_id}/warmup/pause", cast_to=EmailAccount, options=options
        )

    async def warmup_resume(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Resume a paused warmup for an account."""
        return await self._post(
            f"/emails/{email_id}/warmup/resume", cast_to=EmailAccount, options=options
        )

    async def warmup_stop(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAccount:
        """Stop warmup for an account."""
        return await self._post(
            f"/emails/{email_id}/warmup/stop", cast_to=EmailAccount, options=options
        )

    async def warmup_ban_status(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> WarmupBanStatus:
        """Get the warmup ban / blocklist status for an account."""
        return await self._get(
            f"/emails/{email_id}/warmup/ban-status",
            cast_to=WarmupBanStatus,
            options=options,
        )

    async def warmup_appeal(
        self,
        email_id: str,
        *,
        reason: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> WarmupAppeal:
        """Appeal a warmup ban.

        Args:
            email_id: The account id.
            reason: An explanation supporting the appeal.
        """
        return await self._post(
            f"/emails/{email_id}/warmup/appeal",
            cast_to=WarmupAppeal,
            body=drop_not_given({"reason": reason}),
            options=options,
        )

    async def auth_check(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAuthCheck:
        """Run a deliverability authentication check (SPF/DKIM/DMARC)."""
        return await self._get(
            f"/emails/{email_id}/auth-check",
            cast_to=EmailAuthCheck,
            options=options,
        )

    async def refresh_auth_check(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> EmailAuthCheck:
        """Re-run the authentication check and record the verdict.

        Recording it is what lifts the cold-send and warmup gate, so this needs
        a write scope where :meth:`auth_check` only needs a read.
        """
        return await self._post(
            f"/emails/{email_id}/auth-check",
            cast_to=EmailAuthCheck,
            options=options,
        )

    async def tracking_domain(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> TrackingDomainStatus:
        """Read the mailbox's tracking-domain state and the CNAME target.

        Does no DNS work; :meth:`verify_tracking_domain` is the live check.
        """
        return await self._get(
            f"/emails/{email_id}/track",
            cast_to=TrackingDomainStatus,
            options=options,
        )

    async def verify_tracking_domain(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> TrackingDomainStatus:
        """Re-resolve the stored tracking domain and persist the verdict."""
        return await self._post(
            f"/emails/{email_id}/track/verify",
            cast_to=TrackingDomainStatus,
            options=options,
        )

    async def hold(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendLifecycleState:
        """Take the mailbox out of campaign sending until it is released.

        Warmup is untouched, so the mailbox keeps its reputation while it sits
        out. Bodyless and idempotent.
        """
        return await self._post(
            f"/emails/{email_id}/hold", cast_to=SendLifecycleState, options=options
        )

    async def release(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendLifecycleState:
        """Put a held or resting mailbox back into campaign rotation.

        Where it lands is up to its warmup health: an unhealthy mailbox comes
        back as ``resting`` rather than ``active``.
        """
        return await self._post(
            f"/emails/{email_id}/release", cast_to=SendLifecycleState, options=options
        )

    async def sync(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> MailboxSync:
        """Report where the mailbox's import stands and what is holding it."""
        return await self._get(
            f"/emails/{email_id}/sync", cast_to=MailboxSync, options=options
        )

    async def update_sync(
        self,
        email_id: str,
        *,
        skip_folders: Sequence[str],
        options: RequestOptions | None = None,
    ) -> MailboxSyncSettings:
        """Replace the folders the mailbox's sync leaves alone (IMAP only).

        The list is the desired state, so a retry converges. Mail already
        stored from a newly skipped folder is removed and the mailbox is
        re-shipped to its worker, so the change applies on the next pass.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_id: The account id.
            skip_folders: Folder names as :meth:`sync` lists them (at most
                50), matched without regard to case; each also covers its
                subfolders. ``INBOX`` and the sent, drafts, spam, trash and
                archive folders are refused with ``invalid_sync_folder``.
        """
        return await self._put(
            f"/emails/{email_id}/sync",
            cast_to=MailboxSyncSettings,
            body={"skip_folders": list(skip_folders)},
            options=options,
        )

    async def certificates(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> MailboxCertificates:
        """Read an SMTP/IMAP mailbox's certificate policy for each server.

        Contacts no server. A Gmail or Outlook mailbox answers ``400``, since
        it has no certificate choice.

        Requires the ``READ_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/{email_id}/certificates",
            cast_to=MailboxCertificates,
            options=options,
        )

    async def identity(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendIdentity:
        """Read which addresses the mailbox may send as and which it uses.

        Stored state only: the provider is not called. Also says where the
        stored signature came from.

        Requires the ``READ_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/{email_id}/identity", cast_to=SendIdentity, options=options
        )

    async def refresh_identity(
        self,
        email_id: str,
        *,
        import_signature: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SendIdentity:
        """Re-read the send-as list from the provider and store it (Gmail only).

        Storing the list is what a ``send_as_email`` choice is validated
        against, so this needs a write permission. It writes exactly what the
        provider currently says, so a retry converges.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_id: The account id.
            import_signature: Also replace the stored signature with the one
                configured at the provider.
        """
        return await self._post(
            f"/emails/{email_id}/identity/refresh",
            cast_to=SendIdentity,
            body=drop_not_given({"import_signature": import_signature}),
            options=options,
        )

    async def resume_sending(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendPauseRelease:
        """Lift a provider pause on the mailbox's campaign sending.

        Ends a timed pause (``rate_limited``, ``daily_limit``,
        ``sender_blocked``, ``retry``) and releases a ``permanent`` or
        ``domain_auth`` hold. An ``authentication`` hold is cleared by
        reconnecting the mailbox, and an unconfirmed or ``conflict`` hold keeps
        its own recovery. If the provider still refuses, the next send pauses
        the mailbox again. Bodyless and idempotent.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._post(
            f"/emails/{email_id}/resume-sending",
            cast_to=SendPauseRelease,
            options=options,
        )

    async def set_premium_pool_preference(
        self,
        email_id: str,
        *,
        preference: str,
        options: RequestOptions | None = None,
    ) -> PremiumPoolPreference:
        """Set whether the mailbox should take a Premium pool slot.

        ``"auto"`` takes a free slot once the mailbox qualifies, ``"prefer"``
        ranks it ahead of the workspace's other qualifying mailboxes, and
        ``"never"`` keeps it in the Regular pool and gives up any slot it holds
        at once. No preference lowers the bar a mailbox has to meet; the next
        sweep, within 15 minutes, applies ``"auto"`` and ``"prefer"``. The
        value is stored as sent, so a retry is safe.

        Any other value raises :class:`~warmbly.BadRequestError` with code
        ``invalid_premium_pool_preference``. An instance without the Premium
        pool answers ``409`` ``premium_pool_unavailable``.

        Requires the ``WRITE_EMAILS`` permission (member permission
        ``manage_emails``).
        """
        return await self._patch(
            f"/emails/{email_id}/premium-pool",
            cast_to=PremiumPoolPreference,
            body={"preference": preference},
            options=options,
        )

    async def update_direct_tracking(
        self,
        email_id: str,
        *,
        enabled: bool,
        options: RequestOptions | None = None,
    ) -> EmailDirectTracking:
        """Switch open and click tracking on hand-written unibox sends.

        Off by default, and per mailbox: a pixel belongs in a cold sequence
        more comfortably than in a one-to-one reply.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._patch(
            f"/emails/{email_id}/direct-tracking",
            cast_to=EmailDirectTracking,
            body={"enabled": enabled},
            options=options,
        )

    async def bulk_delete(
        self,
        *,
        email_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Delete many mailboxes through the single delete path.

        Answers a result per mailbox, so one failure does not stop the rest.
        Retrying is safe: a mailbox already removed answers ``not_found`` in
        its row.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_ids: The mailboxes to delete (1 to 500).
        """
        return await self._post(
            "/emails/bulk/delete",
            cast_to=BulkMailboxResponse,
            body={"email_ids": list(email_ids)},
            options=options,
        )

    async def bulk_status(
        self,
        *,
        email_ids: Sequence[str],
        status: str,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Switch many mailboxes on or off.

        Sets a state, so a retry converges on the same result.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_ids: The mailboxes to update (1 to 500).
            status: ``"active"`` or ``"inactive"``.
        """
        return await self._post(
            "/emails/bulk/status",
            cast_to=BulkMailboxResponse,
            body={"email_ids": list(email_ids), "status": status},
            options=options,
        )

    async def bulk_warmup(
        self,
        *,
        email_ids: Sequence[str],
        action: str,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Start, pause, resume or stop warmup on many mailboxes.

        Each action sets a state, so a retry converges on the same result.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_ids: The mailboxes to act on (1 to 500).
            action: ``"start"``, ``"pause"``, ``"resume"`` or ``"stop"``.
        """
        return await self._post(
            "/emails/bulk/warmup",
            cast_to=BulkMailboxResponse,
            body={"email_ids": list(email_ids), "action": action},
            options=options,
        )

    async def allowance(
        self, *, options: RequestOptions | None = None
    ) -> MailboxAllowance:
        """Report how many mailboxes the workspace holds and may hold."""
        return await self._get(
            "/emails/allowance", cast_to=MailboxAllowance, options=options
        )

    async def behavior(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendingBehavior:
        """Read a mailbox's sending-behaviour profile.

        A mailbox that has never been configured reads back the defaults, so
        the object is always complete.
        """
        return await self._get(
            f"/emails/{email_id}/behavior", cast_to=SendingBehavior, options=options
        )

    async def update_behavior(
        self,
        email_id: str,
        *,
        enabled: NotGivenOr[bool] = NOT_GIVEN,
        daily_limit_min: NotGivenOr[int] = NOT_GIVEN,
        daily_limit_max: NotGivenOr[int] = NOT_GIVEN,
        hourly_limit_min: NotGivenOr[int] = NOT_GIVEN,
        hourly_limit_max: NotGivenOr[int] = NOT_GIVEN,
        gap_min_seconds: NotGivenOr[int] = NOT_GIVEN,
        gap_max_seconds: NotGivenOr[int] = NOT_GIVEN,
        work_start_min: NotGivenOr[int] = NOT_GIVEN,
        work_start_max: NotGivenOr[int] = NOT_GIVEN,
        work_end_min: NotGivenOr[int] = NOT_GIVEN,
        work_end_max: NotGivenOr[int] = NOT_GIVEN,
        lunch_enabled: NotGivenOr[bool] = NOT_GIVEN,
        lunch_earliest: NotGivenOr[int] = NOT_GIVEN,
        lunch_latest: NotGivenOr[int] = NOT_GIVEN,
        lunch_min_minutes: NotGivenOr[int] = NOT_GIVEN,
        lunch_max_minutes: NotGivenOr[int] = NOT_GIVEN,
        weekdays: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SendingBehavior:
        """Update a mailbox's behaviour profile.

        Omitted fields keep their stored value, so switching the profile on
        does not mean resending every range. A range that cannot produce a
        sane workday is a 400 naming the field.

        Args:
            email_id: The mailbox id.
            enabled: Whether the profile shapes this mailbox's sending.
            daily_limit_min: Fewest cold sends a rolled day may target (1-500).
            daily_limit_max: Most cold sends a rolled day may target (1-500).
            hourly_limit_min: Low end of the hourly ceiling band (1-200).
            hourly_limit_max: High end of the hourly ceiling band (1-200).
            gap_min_seconds: Shortest gap between two sends (30-86400).
            gap_max_seconds: Longest gap between two sends (30-86400).
            work_start_min: Earliest the workday may start, in minutes since
                local midnight.
            work_start_max: Latest the workday may start. Must still precede
                *work_end_min*.
            work_end_min: Earliest the workday may end.
            work_end_max: Latest the workday may end.
            lunch_enabled: Whether the day carries a break.
            lunch_earliest: Earliest the break may start.
            lunch_latest: Latest the break may start.
            lunch_min_minutes: Shortest break (0-240).
            lunch_max_minutes: Longest break (0-240). The break must fit inside
                the shortest possible workday.
            weekdays: Monday-indexed sending-day bitmask (bit 0 is Monday).
        """
        return await self._put(
            f"/emails/{email_id}/behavior",
            cast_to=SendingBehavior,
            body=_behavior_body(
                enabled=enabled,
                daily_limit_min=daily_limit_min,
                daily_limit_max=daily_limit_max,
                hourly_limit_min=hourly_limit_min,
                hourly_limit_max=hourly_limit_max,
                gap_min_seconds=gap_min_seconds,
                gap_max_seconds=gap_max_seconds,
                work_start_min=work_start_min,
                work_start_max=work_start_max,
                work_end_min=work_end_min,
                work_end_max=work_end_max,
                lunch_enabled=lunch_enabled,
                lunch_earliest=lunch_earliest,
                lunch_latest=lunch_latest,
                lunch_min_minutes=lunch_min_minutes,
                lunch_max_minutes=lunch_max_minutes,
                weekdays=weekdays,
            ),
            options=options,
        )

    async def behavior_plan(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> SendingBehaviorPlan:
        """Read the workday this mailbox rolled for the current local date."""
        return await self._get(
            f"/emails/{email_id}/behavior/plan",
            cast_to=SendingBehaviorPlan,
            options=options,
        )

    async def verify(
        self, *, email: str, options: RequestOptions | None = None
    ) -> EmailVerification:
        """Verify an address before sending to it.

        Runs syntax, MX, SMTP RCPT probe, and catch-all detection from a
        non-sending IP, so it never risks a sending mailbox's reputation.
        """
        return await self._post(
            "/emails/verify",
            cast_to=EmailVerification,
            body={"email": email},
            options=options,
        )

    async def send(
        self,
        email_id: str,
        *,
        to: Sequence[str],
        subject: str,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        in_reply_to: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        thread_id: NotGivenOr[str] = NOT_GIVEN,
        send_mode: NotGivenOr[str] = NOT_GIVEN,
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> EmailSendResult:
        """Send a one-off email from this mailbox.

        Args:
            email_id: The id of the mailbox to send from.
            to: Recipient addresses (at least one).
            subject: The email subject.
            body_html: The HTML body.
            body_plain: The plain-text body.
            in_reply_to: ``Message-ID`` values to thread under.
            thread_id: The thread to attach the message to.
            send_mode: ``"instant"`` (the default), ``"smart"`` to slot into
                the mailbox's next scheduler gap, or ``"scheduled"`` to send at
                *scheduled_at*.
            scheduled_at: RFC 3339 send time, at most 29 days out.
        """
        return await self._post(
            f"/emails/{email_id}/send",
            cast_to=EmailSendResult,
            body=_send_body(
                to=to,
                subject=subject,
                body_html=body_html,
                body_plain=body_plain,
                cc=cc,
                bcc=bcc,
                in_reply_to=in_reply_to,
                thread_id=thread_id,
                send_mode=send_mode,
                scheduled_at=scheduled_at,
            ),
            options=options,
        )

    # -- connect API -------------------------------------------------------

    async def connect_smtp_imap(
        self,
        *,
        email: str,
        smtp: Mapping[str, Any],
        imap: Mapping[str, Any],
        name: NotGivenOr[str] = NOT_GIVEN,
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        warmup_days: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnected:
        """Connect one SMTP/IMAP mailbox with its credentials.

        The servers are checked before the mailbox is saved. Requires the
        ``CONNECT_EMAILS`` permission.

        Args:
            email: The mailbox address.
            smtp: The outgoing server: ``{"username", "password", "host",
                "port"}`` plus optional ``security``, ``tls_unverified`` and
                ``tls_pin``.
            imap: The incoming server, shaped like *smtp*.
            name: The sender display name.
            warmup: Starts warmup as the mailbox connects: ``{"enabled": True}``
                plus optional ``start``, ``max``, ``increase`` and
                ``reply_rate`` (1-100); an omitted setting keeps the default.
            warmup_days: The weekdays warmup sends on, as on :meth:`update`.
                Setting it alone leaves warmup off.
            options: Per-request overrides.
        """
        return await self._post(
            "/emails/connect/smtp-imap",
            cast_to=MailboxConnected,
            body=_connect_smtp_body(
                email=email,
                smtp=smtp,
                imap=imap,
                name=name,
                warmup=warmup,
                warmup_days=warmup_days,
            ),
            options=options,
        )

    async def connect_smtp_imap_bulk(
        self,
        *,
        accounts: Sequence[Mapping[str, Any]],
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnectBulkResult:
        """Connect up to 50 SMTP/IMAP mailboxes with one warmup setting.

        Answers with a row per account; one failure does not stop the rest,
        and an account that is already connected is ``skipped``. Requires the
        ``CONNECT_EMAILS`` permission.

        Args:
            accounts: The mailboxes, each ``{"email", "smtp", "imap"}`` plus
                an optional ``name`` and ``warmup_days``, shaped like
                :meth:`connect_smtp_imap`.
            warmup: The warmup every connected mailbox starts with, shaped
                like :meth:`connect_smtp_imap`'s *warmup*.
            options: Per-request overrides.
        """
        return await self._post(
            "/emails/connect/smtp-imap/bulk",
            cast_to=MailboxConnectBulkResult,
            body=drop_not_given(
                {"accounts": [dict(a) for a in accounts], "warmup": warmup}
            ),
            options=options,
        )

    async def connect_oauth(
        self,
        *,
        provider: str,
        refresh_token: NotGivenOr[str] = NOT_GIVEN,
        code: NotGivenOr[str] = NOT_GIVEN,
        redirect_uri: NotGivenOr[str] = NOT_GIVEN,
        code_verifier: NotGivenOr[str] = NOT_GIVEN,
        email: NotGivenOr[str] = NOT_GIVEN,
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnected:
        """Connect the mailbox a sign-in through the workspace's own OAuth app completed.

        Hand over a *refresh_token*, or an authorization *code* with the
        *redirect_uri* (and PKCE *code_verifier*) it was issued for. A mailbox
        the workspace already has gets its token renewed (``renewed`` is
        ``True`` and its warmup is left as it is). Requires the
        ``CONNECT_EMAILS`` permission.

        Args:
            provider: ``"gmail"`` or ``"outlook"``.
            refresh_token: A refresh token the app obtained.
            code: An authorization code, instead of a refresh token.
            redirect_uri: The redirect URI *code* was issued for.
            code_verifier: The PKCE verifier *code* was issued with.
            email: When set, the address the sign-in must belong to.
            warmup: Shaped like :meth:`connect_smtp_imap`'s *warmup*.
            options: Per-request overrides.
        """
        return await self._post(
            "/emails/connect/oauth",
            cast_to=MailboxConnected,
            body=_connect_oauth_body(
                provider=provider,
                refresh_token=refresh_token,
                code=code,
                redirect_uri=redirect_uri,
                code_verifier=code_verifier,
                email=email,
                warmup=warmup,
            ),
            options=options,
        )

    async def connect_oauth_bulk(
        self,
        *,
        grants: Sequence[Mapping[str, Any]],
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnectBulkResult:
        """Hand over up to 50 completed OAuth sign-ins with one warmup setting.

        Answers with a row per sign-in (``connected``, ``renewed`` or
        ``failed``). Requires the ``CONNECT_EMAILS`` permission.

        Args:
            grants: The sign-ins, each shaped like :meth:`connect_oauth`'s
                arguments: ``{"provider", "refresh_token"}`` or
                ``{"provider", "code", "redirect_uri", "code_verifier"}``,
                plus an optional ``email``.
            warmup: Shaped like :meth:`connect_smtp_imap`'s *warmup*.
            options: Per-request overrides.
        """
        return await self._post(
            "/emails/connect/oauth/bulk",
            cast_to=MailboxConnectBulkResult,
            body=drop_not_given(
                {"grants": [dict(g) for g in grants], "warmup": warmup}
            ),
            options=options,
        )

    async def create_connect_link(
        self,
        *,
        provider: str,
        email: NotGivenOr[str] = NOT_GIVEN,
        warmup: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        return_url: NotGivenOr[str] = NOT_GIVEN,
        expires_in_hours: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxConnectLink:
        """Create a single-use sign-in link that connects one mailbox.

        The link's ``url`` is in this response only. Requires the
        ``CONNECT_EMAILS`` permission.

        Args:
            provider: ``"gmail"`` or ``"outlook"``.
            email: The address the sign-in must belong to.
            warmup: Shaped like :meth:`connect_smtp_imap`'s *warmup*.
            return_url: An ``https`` URL the owner is sent back to afterwards.
            expires_in_hours: How long the link stays open, 1 to 168
                (default 72).
            options: Per-request overrides.
        """
        return await self._post(
            "/emails/connect/links",
            cast_to=MailboxConnectLink,
            body=_connect_link_body(
                provider=provider,
                email=email,
                warmup=warmup,
                return_url=return_url,
                expires_in_hours=expires_in_hours,
            ),
            options=options,
        )

    def list_connect_links(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[MailboxConnectLink]:
        """List the workspace's sign-in links, newest first (auto-paginating).

        Requires the ``CONNECT_EMAILS`` permission.

        Args:
            limit: Links per page, 1 to 100 (default 25).
            cursor: Opaque pagination cursor from a previous page.
            options: Per-request overrides.
        """
        return self._get_api_list(
            "/emails/connect/links",
            model=MailboxConnectLink,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    async def retrieve_connect_link(
        self, link_id: str, *, options: RequestOptions | None = None
    ) -> MailboxConnectLink:
        """Retrieve one sign-in link (without its URL).

        Requires the ``CONNECT_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/connect/links/{link_id}",
            cast_to=MailboxConnectLink,
            options=options,
        )

    async def revoke_connect_link(
        self, link_id: str, *, options: RequestOptions | None = None
    ) -> MailboxConnectLink:
        """Revoke a sign-in link and return it as it now stands.

        A link that already connected its mailbox is left as it is. Requires
        the ``CONNECT_EMAILS`` permission.
        """
        return await self._delete(
            f"/emails/connect/links/{link_id}",
            cast_to=MailboxConnectLink,
            options=options,
        )

    async def list_oauth_apps(
        self, *, options: RequestOptions | None = None
    ) -> MailboxOAuthApps:
        """List the workspace's own Google and Microsoft OAuth clients.

        Secrets are never included. Requires the ``CONNECT_EMAILS``
        permission (Partnership plan only).
        """
        return await self._get(
            "/emails/oauth-apps", cast_to=MailboxOAuthApps, options=options
        )

    async def put_oauth_app(
        self,
        provider: str,
        *,
        client_id: str,
        client_secret: NotGivenOr[str] = NOT_GIVEN,
        app_name: NotGivenOr[str] = NOT_GIVEN,
        redirect_url: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxOAuthApp:
        """Save the workspace's own OAuth client for a mailbox provider.

        Mailboxes then sign in through this client instead of Warmbly's.
        Requires the ``CONNECT_EMAILS`` permission (Partnership plan only).

        Args:
            provider: ``"gmail"`` or ``"outlook"``.
            client_id: The OAuth client id.
            client_secret: The client secret; omitted or empty keeps the
                stored one.
            app_name: A display name for the client.
            redirect_url: A custom callback the client registered; omitted
                uses the default from :meth:`list_oauth_apps`.
            options: Per-request overrides.
        """
        return await self._put(
            f"/emails/oauth-apps/{provider}",
            cast_to=MailboxOAuthApp,
            body=_oauth_app_body(
                client_id=client_id,
                client_secret=client_secret,
                app_name=app_name,
                redirect_url=redirect_url,
            ),
            options=options,
        )

    async def delete_oauth_app(
        self, provider: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove the workspace's own OAuth client for a provider (``204``).

        Refused while mailboxes still hold grants it issued. Requires the
        ``CONNECT_EMAILS`` permission (Partnership plan only).

        Args:
            provider: ``"gmail"`` or ``"outlook"``.
            options: Per-request overrides.
        """
        return await self._delete(
            f"/emails/oauth-apps/{provider}", cast_to=type(None), options=options
        )

    # -- client connect links ----------------------------------------------

    async def create_client_link(
        self,
        *,
        providers: Sequence[str],
        max_mailboxes: int,
        label: NotGivenOr[str] = NOT_GIVEN,
        expires_in_days: NotGivenOr[int] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        warmup: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ClientConnectLinkCreated:
        """Create a link a client uses to connect mailboxes without an account.

        The ``url`` is in this response only. A retry with the same
        ``Idempotency-Key`` (sent automatically, or pass
        ``options={"idempotency_key": ...}``) replays the same link. Requires
        the ``WRITE_EMAILS`` permission.

        Args:
            providers: Ways the client may connect: ``"gmail"``,
                ``"outlook"``, ``"smtp_imap"`` and/or ``"vendor"``.
            max_mailboxes: How many mailboxes the link may connect, 1 to 500.
            label: A name for the link.
            expires_in_days: How long the link stays open, 1 to 90
                (default 7).
            tag_ids: Tag ids applied to each connected mailbox (at most 20).
            warmup: Start warmup on each connected mailbox.
            options: Per-request overrides.
        """
        return await self._post(
            "/emails/client-links",
            cast_to=ClientConnectLinkCreated,
            body=_client_link_body(
                providers=providers,
                max_mailboxes=max_mailboxes,
                label=label,
                expires_in_days=expires_in_days,
                tag_ids=tag_ids,
                warmup=warmup,
            ),
            options=options,
        )

    def list_client_links(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[ClientConnectLink]:
        """List the workspace's client connect links (auto-paginating).

        Requires the ``READ_EMAILS`` permission.

        Args:
            limit: Links per page, 1 to 100 (default 50).
            cursor: Opaque pagination cursor from a previous page.
            options: Per-request overrides.
        """
        return self._get_api_list(
            "/emails/client-links",
            model=ClientConnectLink,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    async def list_client_link_uses(
        self, link_id: str, *, options: RequestOptions | None = None
    ) -> ClientConnectLinkUses:
        """List the mailboxes a client connect link connected.

        Requires the ``READ_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/client-links/{link_id}/uses",
            cast_to=ClientConnectLinkUses,
            options=options,
        )

    async def revoke_client_link(
        self, link_id: str, *, options: RequestOptions | None = None
    ) -> ClientConnectLink:
        """Revoke a client connect link.

        A repeat returns the already revoked link, so a retry is safe.
        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._post(
            f"/emails/client-links/{link_id}/revoke",
            cast_to=ClientConnectLink,
            options=options,
        )

    # -- warmup filter tag -------------------------------------------------

    async def warmup_filter_tag(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> WarmupFilterTag:
        """Read the code appended to warmup mail this mailbox receives.

        ``tag`` is ``None`` when the filter tag is off. Requires the
        ``READ_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/{email_id}/warmup-filter-tag",
            cast_to=WarmupFilterTag,
            options=options,
        )

    async def set_warmup_filter_tag(
        self,
        email_id: str,
        *,
        tag: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> WarmupFilterTag:
        """Turn the warmup filter tag on, with a chosen or a new random code.

        Without *tag* each call issues a new random code; pass
        ``options={"idempotency_key": ...}`` so a retry returns the first one
        (it is sent as the ``Idempotency-Key`` header on this ``PUT``).
        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_id: The account id.
            tag: The code to use: 6 to 40 letters, digits, spaces, hyphens or
                underscores, and not a word that describes the mail as
                warmup, automated or a test (``invalid_filter_tag``).
            options: Per-request overrides.
        """
        return await self._put(
            f"/emails/{email_id}/warmup-filter-tag",
            cast_to=WarmupFilterTag,
            body=drop_not_given({"tag": tag}),
            options=_put_idempotency(options),
        )

    async def clear_warmup_filter_tag(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> WarmupFilterTag:
        """Turn the warmup filter tag off (``tag`` reads ``None``).

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._delete(
            f"/emails/{email_id}/warmup-filter-tag",
            cast_to=WarmupFilterTag,
            options=options,
        )

    # -- bulk update and sign-in -------------------------------------------

    async def bulk_update(
        self,
        *,
        email_ids: Sequence[str],
        name: NotGivenOr[str] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        reply_to: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        campaign_limit: NotGivenOr[int] = NOT_GIVEN,
        min_wait_time: NotGivenOr[int] = NOT_GIVEN,
        signature_plain: NotGivenOr[str] = NOT_GIVEN,
        signature_html: NotGivenOr[str] = NOT_GIVEN,
        signature_sync: NotGivenOr[bool] = NOT_GIVEN,
        signature_code: NotGivenOr[bool] = NOT_GIVEN,
        save_to_sent: NotGivenOr[bool] = NOT_GIVEN,
        warmup: NotGivenOr[bool] = NOT_GIVEN,
        warmup_base: NotGivenOr[int] = NOT_GIVEN,
        warmup_max: NotGivenOr[int] = NOT_GIVEN,
        warmup_increase: NotGivenOr[int] = NOT_GIVEN,
        warmup_reply_rate: NotGivenOr[int] = NOT_GIVEN,
        warmup_tag: NotGivenOr[str] = NOT_GIVEN,
        warmup_start_time: NotGivenOr[str] = NOT_GIVEN,
        warmup_end_time: NotGivenOr[str] = NOT_GIVEN,
        warmup_days: NotGivenOr[int] = NOT_GIVEN,
        warmup_volume_mode: NotGivenOr[str] = NOT_GIVEN,
        send_as_email: NotGivenOr[str] = NOT_GIVEN,
        test_mode: NotGivenOr[str] = NOT_GIVEN,
        test_send_enabled: NotGivenOr[bool] = NOT_GIVEN,
        test_receive_enabled: NotGivenOr[bool] = NOT_GIVEN,
        shared_daily_limit: NotGivenOr[int] = NOT_GIVEN,
        rolling_recipient_limit: NotGivenOr[int] = NOT_GIVEN,
        send_recovery_resolution: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        warmup_placement: NotGivenOr[str] = NOT_GIVEN,
        warmup_folder: NotGivenOr[str] = NOT_GIVEN,
        warmup_retention_days: NotGivenOr[int] = NOT_GIVEN,
        relay_folder_moves: NotGivenOr[bool] = NOT_GIVEN,
        external_warmup: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Apply one :meth:`update` to many mailboxes.

        Takes the same settings as :meth:`update`; only the ones you pass
        change. The body states values, not deltas, so a retry converges on
        the same settings. Answers a result per mailbox, so one failure does
        not stop the rest.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            email_ids: The mailboxes to update (1 to 500).
        """
        return await self._post(
            "/emails/bulk/update",
            cast_to=BulkMailboxResponse,
            body={
                "email_ids": list(email_ids),
                "changes": _update_body(
                    name=name,
                    status=status,
                    reply_to=reply_to,
                    timezone=timezone,
                    tags=tags,
                    campaign_limit=campaign_limit,
                    min_wait_time=min_wait_time,
                    signature_plain=signature_plain,
                    signature_html=signature_html,
                    signature_sync=signature_sync,
                    signature_code=signature_code,
                    save_to_sent=save_to_sent,
                    warmup=warmup,
                    warmup_base=warmup_base,
                    warmup_max=warmup_max,
                    warmup_increase=warmup_increase,
                    warmup_reply_rate=warmup_reply_rate,
                    warmup_tag=warmup_tag,
                    warmup_start_time=warmup_start_time,
                    warmup_end_time=warmup_end_time,
                    warmup_days=warmup_days,
                    warmup_volume_mode=warmup_volume_mode,
                    send_as_email=send_as_email,
                    test_mode=test_mode,
                    test_send_enabled=test_send_enabled,
                    test_receive_enabled=test_receive_enabled,
                    shared_daily_limit=shared_daily_limit,
                    rolling_recipient_limit=rolling_recipient_limit,
                    send_recovery_resolution=send_recovery_resolution,
                    warmup_placement=warmup_placement,
                    warmup_folder=warmup_folder,
                    warmup_retention_days=warmup_retention_days,
                    relay_folder_moves=relay_folder_moves,
                    external_warmup=external_warmup,
                ),
            },
            options=options,
        )

    async def signin(
        self, email_id: str, *, options: RequestOptions | None = None
    ) -> MailboxSignin:
        """Report how a mailbox signs in and the switches that can succeed for it.

        Requires the ``READ_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/{email_id}/signin", cast_to=MailboxSignin, options=options
        )

    async def graphkit_connection(
        self, *, options: RequestOptions | None = None
    ) -> GraphKitConnection:
        """Report the workspace's GraphKit connection and what you may link.

        Requires the ``GRAPHKIT`` or ``INTEGRATIONS`` permission. A key held to
        some mailboxes is refused.
        """
        return await self._get(
            "/graphkit/connection", cast_to=GraphKitConnection, options=options
        )

    # -- mailbox imports ---------------------------------------------------

    async def preview_import(
        self,
        *,
        file: NotGivenOr[bytes] = NOT_GIVEN,
        filename: str = "mailboxes.csv",
        content_type: str = "text/csv",
        text: NotGivenOr[str] = NOT_GIVEN,
        mapping: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        import_options: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImportPreview:
        """Show what importing a mailbox file would do, without doing any of it.

        Send a CSV or spreadsheet as ``file`` (up to 10 MB), or a pasted list
        as ``text``. The answer maps the columns, checks every row and domain,
        and names the issues to fix first.

        Requires the ``CONNECT_EMAILS`` permission. A key held to some
        mailboxes is refused.

        Args:
            file: The raw file bytes.
            filename: The filename (its extension selects the parser).
            content_type: The file's MIME type.
            text: A pasted list, used when no ``file`` is given.
            mapping: Column index (as a string) to field, overriding the guess.
            import_options: ``has_header``, ``shared_password``,
                ``on_existing``, ``save_mapping``, ``settings`` (tag ids,
                limits, warmup, reply-to, signature, timezone),
                ``tracking_domains`` and ``redirects``. ``settings`` takes
                ``warmup_days`` for new mailboxes; set
                ``update_existing_warmup_days`` to apply it to connected ones
                too, which also needs the ``WRITE_EMAILS`` permission.
        """
        return await self._client.request(
            cast_to=MailboxImportPreview,
            method="POST",
            path="/emails/imports/preview",
            files=_import_parts(
                file=file,
                filename=filename,
                content_type=content_type,
                text=text,
                mapping=mapping,
                import_options=import_options,
            ),
            options=options,
        )

    async def create_import(
        self,
        *,
        file: NotGivenOr[bytes] = NOT_GIVEN,
        filename: str = "mailboxes.csv",
        content_type: str = "text/csv",
        text: NotGivenOr[str] = NOT_GIVEN,
        mapping: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        import_options: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImport:
        """Import mailboxes from a file or pasted list in the background.

        Takes the same arguments as :meth:`preview_import`. Follow progress
        with :meth:`retrieve_import` or the ``MAILBOX_IMPORT_PROGRESS`` gateway
        event. The upload is multipart, so the SDK does not resend it after a
        failure; a repeated import finds the first one's mailboxes connected
        and updates them.

        Requires the ``CONNECT_EMAILS`` permission. A key held to some
        mailboxes is refused.
        """
        return await self._client.request(
            cast_to=MailboxImport,
            method="POST",
            path="/emails/imports",
            files=_import_parts(
                file=file,
                filename=filename,
                content_type=content_type,
                text=text,
                mapping=mapping,
                import_options=import_options,
            ),
            options=options,
        )

    def list_imports(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[MailboxImport]:
        """List mailbox imports, newest first (auto-paginating).

        Requires the ``WRITE_EMAILS`` permission. A key held to some mailboxes
        is refused.

        Args:
            limit: Imports per page, up to 100.
            cursor: Opaque pagination cursor from a previous page.
        """
        return self._get_api_list(
            "/emails/imports",
            model=MailboxImport,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    async def retrieve_import(
        self, import_id: str, *, options: RequestOptions | None = None
    ) -> MailboxImport:
        """Retrieve one mailbox import and its progress.

        Requires the ``READ_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/imports/{import_id}", cast_to=MailboxImport, options=options
        )

    def list_import_rows(
        self,
        import_id: str,
        *,
        status: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        cause: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[MailboxImportRow]:
        """List an import's rows (auto-paginating).

        Requires the ``WRITE_EMAILS`` permission. A key held to some mailboxes
        is refused.

        Args:
            status: Only rows in these states (``queued``, ``running``,
                ``connected``, ``updated``, ``skipped``, ``failed``,
                ``needs_signin``, ``cancelled``).
            cause: Only rows that failed for this cause.
            limit: Rows per page, up to 200.
            cursor: Opaque pagination cursor from a previous page.
        """
        return self._get_api_list(
            f"/emails/imports/{import_id}/rows",
            model=MailboxImportRow,
            query={
                "status": ",".join(status) if is_given(status) else status,
                "cause": cause,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    async def fix_import_row(
        self,
        import_id: str,
        line: int,
        *,
        password: NotGivenOr[str] = NOT_GIVEN,
        app_password: NotGivenOr[str] = NOT_GIVEN,
        username: NotGivenOr[str] = NOT_GIVEN,
        smtp: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        imap: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImportRow:
        """Correct one failed row and queue it again.

        A row that already connected is refused, so a retry is safe.

        Requires the ``CONNECT_EMAILS`` permission.

        Args:
            line: The row's ``line`` number.
            smtp: ``host``, ``port``, ``security``, ``username`` and
                ``password`` for the SMTP leg; omitted keys keep their value.
            imap: The same for the IMAP leg.
        """
        return await self._patch(
            f"/emails/imports/{import_id}/rows/{line}",
            cast_to=MailboxImportRow,
            body=drop_not_given(
                {
                    "password": password,
                    "app_password": app_password,
                    "username": username,
                    "smtp": smtp,
                    "imap": imap,
                }
            ),
            options=options,
        )

    async def retry_import(
        self,
        import_id: str,
        *,
        cause: NotGivenOr[str] = NOT_GIVEN,
        lines: NotGivenOr[Sequence[int]] = NOT_GIVEN,
        password: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImport:
        """Queue an import's failed rows again.

        Only failed rows are requeued, so repeating the call cannot connect
        anything twice. Requires the ``WRITE_EMAILS`` permission, and
        ``CONNECT_EMAILS`` as well when you pass a ``password``.

        Args:
            cause: Only rows that failed for this cause.
            lines: Only these rows.
            password: A new password for the retried rows.
        """
        return await self._post(
            f"/emails/imports/{import_id}/retry",
            cast_to=MailboxImport,
            body=drop_not_given({"cause": cause, "lines": lines, "password": password}),
            options=options,
        )

    async def cancel_import(
        self, import_id: str, *, options: RequestOptions | None = None
    ) -> MailboxImport:
        """Stop an import; rows not yet worked are cancelled.

        Cancelling twice is a no-op. Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._post(
            f"/emails/imports/{import_id}/cancel",
            cast_to=MailboxImport,
            options=options,
        )

    async def dismiss_import(
        self, import_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Hide an import from the recent list, stopping it first if it still runs.

        A repeat changes nothing. Requires the ``WRITE_EMAILS`` permission.
        """
        await self._post(
            f"/emails/imports/{import_id}/dismiss",
            cast_to=type(None),
            options=options,
        )

    # -- administrator grants ----------------------------------------------

    async def grant_config(
        self, *, options: RequestOptions | None = None
    ) -> MailboxGrantConfig:
        """Report whether this server takes Google and Microsoft administrator grants.

        Requires the ``READ_EMAILS`` permission.
        """
        return await self._get(
            "/emails/grants/config", cast_to=MailboxGrantConfig, options=options
        )

    def list_grants(
        self, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[MailboxGrant]:
        """List the workspace's administrator grants.

        Requires the ``READ_EMAILS`` permission. A key held to some mailboxes
        is refused.
        """
        return self._get_api_list("/emails/grants", model=MailboxGrant, options=options)

    async def signin_migration(
        self, *, options: RequestOptions | None = None
    ) -> SigninMigrations:
        """List the mailboxes still on the per-mailbox Google sign-in, by domain.

        Requires the ``READ_EMAILS`` permission.
        """
        return await self._get(
            "/emails/grants/migration", cast_to=SigninMigrations, options=options
        )

    async def start_google_grant(
        self,
        *,
        domain: str,
        admin_email: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> GoogleGrantStart:
        """Start proving control of a Google Workspace domain.

        Requires the ``CONNECT_EMAILS`` permission. Refused on a Partnership
        plan workspace.
        """
        return await self._post(
            "/emails/grants/google/start",
            cast_to=GoogleGrantStart,
            body=drop_not_given({"domain": domain, "admin_email": admin_email}),
            options=options,
        )

    async def finish_google_grant(
        self,
        *,
        domain: NotGivenOr[str] = NOT_GIVEN,
        admin_email: NotGivenOr[str] = NOT_GIVEN,
        state: NotGivenOr[str] = NOT_GIVEN,
        code: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxGrant:
        """Record a Google Workspace grant once the domain is proven.

        Pass ``state`` and ``code`` after an administrator sign-in, or
        ``domain`` (and ``admin_email``) once the DNS record is in place. A
        sign-in state is single-use; repeating a DNS finish re-verifies the
        same grant.

        Requires the ``CONNECT_EMAILS`` permission.
        """
        return await self._post(
            "/emails/grants/google/finish",
            cast_to=MailboxGrant,
            body=drop_not_given(
                {
                    "state": state,
                    "code": code,
                    "domain": domain,
                    "admin_email": admin_email,
                }
            ),
            options=options,
        )

    async def create_microsoft_consent_link(
        self, *, domain: str, options: RequestOptions | None = None
    ) -> MicrosoftConsentLink:
        """Create the link a Microsoft 365 administrator opens to consent.

        ``consented`` is ``True`` and no link is returned when the tenant
        already consented. Requires the ``CONNECT_EMAILS`` permission. Refused
        on a Partnership plan workspace.
        """
        return await self._post(
            "/emails/grants/microsoft/consent-links",
            cast_to=MicrosoftConsentLink,
            body={"domain": domain},
            options=options,
        )

    async def retrieve_grant(
        self, grant_id: str, *, options: RequestOptions | None = None
    ) -> MailboxGrant:
        """Retrieve one administrator grant.

        Requires the ``READ_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/grants/{grant_id}", cast_to=MailboxGrant, options=options
        )

    async def check_grant(
        self, grant_id: str, *, options: RequestOptions | None = None
    ) -> MailboxGrant:
        """Check that a grant still works, and record the result.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._post(
            f"/emails/grants/{grant_id}/check", cast_to=MailboxGrant, options=options
        )

    async def delete_grant(
        self, grant_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove an administrator grant.

        Requires the ``WRITE_EMAILS`` permission.
        """
        await self._delete(
            f"/emails/grants/{grant_id}", cast_to=type(None), options=options
        )

    def list_grant_users(
        self, grant_id: str, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[GrantDirectoryUser]:
        """List the accounts in a granted domain or tenant.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get_api_list(
            f"/emails/grants/{grant_id}/users",
            model=GrantDirectoryUser,
            options=options,
        )

    async def connect_grant_users(
        self,
        grant_id: str,
        *,
        user_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        connect_all: NotGivenOr[bool] = NOT_GIVEN,
        import_options: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImport:
        """Connect accounts from a grant as a background import.

        Requires the ``CONNECT_EMAILS`` permission. Refused on a Partnership
        plan workspace.

        Args:
            user_ids: The :class:`GrantDirectoryUser` ids to connect.
            connect_all: Connect every enabled account not yet connected (sent
                as ``all``).
            import_options: The import options, as on :meth:`preview_import`.
        """
        return await self._post(
            f"/emails/grants/{grant_id}/connect",
            cast_to=MailboxImport,
            body=drop_not_given(
                {"user_ids": user_ids, "all": connect_all, "options": import_options}
            ),
            options=options,
        )

    # -- sending domains ---------------------------------------------------

    def list_sending_domains(
        self, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[SendingDomain]:
        """List the domains the workspace sends from, with tracking and redirect state.

        Requires the ``READ_EMAILS`` permission. A key held to some mailboxes
        is refused.
        """
        return self._get_api_list(
            "/emails/domains", model=SendingDomain, options=options
        )

    async def bulk_domain_setup(
        self,
        *,
        domains: Sequence[str],
        tracking_label: NotGivenOr[str] = NOT_GIVEN,
        redirect_url: NotGivenOr[str] = NOT_GIVEN,
        tracking_hosts: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        redirect_urls: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        served_by: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> DomainSetupResults:
        """Set a tracking subdomain and a root redirect on up to 100 domains.

        Each domain goes through its vendor when the vendor's API can, else
        with DNS you add. Every row reports its own outcome, and each setting
        is set, not added, so a retry is safe.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            tracking_label: Sets ``<label>.<domain>`` as each domain's tracking host.
            redirect_url: Sends each domain's root to this website.
            tracking_hosts: Per-domain tracking hosts, overriding the label.
            redirect_urls: Per-domain redirect targets, overriding the URL.
            served_by: ``instance`` or ``cloud``; omit to keep each domain's choice.
        """
        return await self._post(
            "/emails/domains/bulk",
            cast_to=DomainSetupResults,
            body=drop_not_given(
                {
                    "domains": list(domains),
                    "tracking_label": tracking_label,
                    "redirect_url": redirect_url,
                    "tracking_hosts": tracking_hosts,
                    "redirect_urls": redirect_urls,
                    "served_by": served_by,
                }
            ),
            options=options,
        )

    async def tracking_suggestion(
        self, domain: str, *, options: RequestOptions | None = None
    ) -> TrackingSuggestion:
        """Suggest the tracking host for one of the workspace's sending domains.

        Requires the ``READ_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/domains/{domain}/tracking-suggestion",
            cast_to=TrackingSuggestion,
            options=options,
        )

    async def set_domain_tracking(
        self, domain: str, *, host: str, options: RequestOptions | None = None
    ) -> DomainTrackingResult:
        """Use one tracking host for every mailbox on a domain.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._put(
            f"/emails/domains/{domain}/tracking",
            cast_to=DomainTrackingResult,
            body={"host": host},
            options=options,
        )

    async def set_domain_vendor_tracking(
        self, domain: str, *, host: str, options: RequestOptions | None = None
    ) -> DomainTrackingResult:
        """Have the domain's inbox vendor write the tracking CNAME, then use the host.

        The record is upserted and the host set, so a retry is safe.
        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._post(
            f"/emails/domains/{domain}/vendor-tracking",
            cast_to=DomainTrackingResult,
            body={"host": host},
            options=options,
        )

    async def set_domain_redirect(
        self,
        domain: str,
        *,
        target_url: str,
        include_www: NotGivenOr[bool] = NOT_GIVEN,
        served_by: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> DomainRedirect:
        """Send a sending domain's bare root to a website.

        Idempotent: the domain keeps its verification record.
        Requires the ``WRITE_EMAILS`` permission.

        Args:
            target_url: Where visitors go.
            include_www: Redirect ``www.`` as well (the server's default is ``True``).
            served_by: ``instance`` or ``cloud``; omit to keep the current choice.
        """
        return await self._put(
            f"/emails/domains/{domain}/redirect",
            cast_to=DomainRedirect,
            body=drop_not_given(
                {
                    "target_url": target_url,
                    "include_www": include_www,
                    "served_by": served_by,
                }
            ),
            options=options,
        )

    async def verify_domain_redirect(
        self, domain: str, *, options: RequestOptions | None = None
    ) -> DomainRedirect:
        """Check a domain's redirect records and reach again.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._post(
            f"/emails/domains/{domain}/redirect/verify",
            cast_to=DomainRedirect,
            options=options,
        )

    async def verify_redirect_website(
        self, domain: str, *, target_url: str, options: RequestOptions | None = None
    ) -> RedirectWebsite:
        """Prove the redirect target's website belongs to the workspace.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._post(
            f"/emails/domains/{domain}/redirect/website",
            cast_to=RedirectWebsite,
            body={"target_url": target_url},
            options=options,
        )

    async def delete_domain_redirect(
        self, domain: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove a domain's redirect.

        Requires the ``WRITE_EMAILS`` permission.
        """
        await self._delete(
            f"/emails/domains/{domain}/redirect", cast_to=type(None), options=options
        )

    async def set_domain_vendor_forwarding(
        self, domain: str, *, url: str, options: RequestOptions | None = None
    ) -> VendorDomainLink:
        """Have the inbox vendor holding the domain forward its root.

        An empty ``url`` removes the forwarding where the vendor allows.
        Idempotent. Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._put(
            f"/emails/domains/{domain}/vendor-forwarding",
            cast_to=VendorDomainLink,
            body={"url": url},
            options=options,
        )

    # -- inbox vendors -----------------------------------------------------

    def vendor_catalog(
        self, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[MailboxVendor]:
        """List the supported inbox vendors and what connecting each asks for.

        Requires the ``READ_EMAILS`` permission.
        """
        return self._get_api_list(
            "/emails/vendors/catalog", model=MailboxVendor, options=options
        )

    def list_vendors(
        self, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[VendorConnection]:
        """List the workspace's saved inbox vendor accounts.

        Requires the ``WRITE_EMAILS`` permission. A key held to some mailboxes
        is refused.
        """
        return self._get_api_list(
            "/emails/vendors", model=VendorConnection, options=options
        )

    async def create_vendor(
        self,
        *,
        vendor: str,
        fields: Mapping[str, str],
        label: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorConnection:
        """Save an inbox vendor account after verifying its key.

        Requires the ``CONNECT_EMAILS`` permission.

        Args:
            vendor: A catalog ``id`` (see :meth:`vendor_catalog`).
            fields: The credential fields the catalog entry asks for, by ``key``.
            label: A name for the account.
        """
        return await self._post(
            "/emails/vendors",
            cast_to=VendorConnection,
            body=drop_not_given({"vendor": vendor, "label": label, "fields": fields}),
            options=options,
        )

    async def update_vendor(
        self,
        connection_id: str,
        *,
        label: NotGivenOr[str] = NOT_GIVEN,
        fields: NotGivenOr[Mapping[str, str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorConnection:
        """Rename a vendor account, or replace its key after verifying it.

        Requires the ``CONNECT_EMAILS`` permission.
        """
        return await self._patch(
            f"/emails/vendors/{connection_id}",
            cast_to=VendorConnection,
            body=drop_not_given({"label": label, "fields": fields}),
            options=options,
        )

    async def delete_vendor(
        self, connection_id: str, *, options: RequestOptions | None = None
    ) -> None:
        """Remove a saved vendor account.

        Requires the ``WRITE_EMAILS`` permission.
        """
        await self._delete(
            f"/emails/vendors/{connection_id}", cast_to=type(None), options=options
        )

    async def list_vendor_mailboxes(
        self,
        connection_id: str,
        *,
        offset: NotGivenOr[int] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorMailboxPage:
        """List the mailboxes on a vendor account.

        Pass ``offset``, ``limit`` or ``status`` for one page with counts and
        ``next_offset``; without them every mailbox comes back at once.

        Requires the ``WRITE_EMAILS`` permission. A key held to some mailboxes
        is refused.

        Args:
            offset: Mailboxes to skip.
            limit: Mailboxes per page, 1 to 500 (default 50).
            status: ``"active"`` for active mailboxes only.
        """
        return await self._get(
            f"/emails/vendors/{connection_id}/mailboxes",
            cast_to=VendorMailboxPage,
            query={"offset": offset, "limit": limit, "status": status},
            options=options,
        )

    async def import_vendor_mailboxes(
        self,
        connection_id: str,
        *,
        mailbox_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        connect_all: NotGivenOr[bool] = NOT_GIVEN,
        all_non_admin: NotGivenOr[bool] = NOT_GIVEN,
        new_only: NotGivenOr[bool] = NOT_GIVEN,
        import_options: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> MailboxImport:
        """Import picked vendor mailboxes in the background.

        Each password is read from the vendor as its row is worked. Repeating
        the call updates what the first one connected.

        Requires the ``WRITE_EMAILS`` permission, and ``CONNECT_EMAILS`` when
        ``import_options`` carries a password.

        Args:
            mailbox_ids: The :class:`VendorMailbox` ids to import.
            connect_all: Import every mailbox (sent as ``all``).
            all_non_admin: Import every mailbox but the admin ones.
            new_only: Leave out mailboxes already connected.
            import_options: The import options, as on :meth:`preview_import`.
        """
        return await self._post(
            f"/emails/vendors/{connection_id}/import",
            cast_to=MailboxImport,
            body=drop_not_given(
                {
                    "mailbox_ids": mailbox_ids,
                    "all": connect_all,
                    "all_non_admin": all_non_admin,
                    "new_only": new_only,
                    "options": import_options,
                }
            ),
            options=options,
        )

    async def reconnect_vendor_mailboxes(
        self,
        connection_id: str,
        *,
        email_account_id: NotGivenOr[str] = NOT_GIVEN,
        email_account_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorReconnect:
        """Have the vendor sign in again as its Google mailboxes, renewing each in place.

        Pass one ``email_account_id`` or several ``email_account_ids`` (not
        both); with neither, every mailbox of the connection is reconnected.
        Follow it with :meth:`vendor_reconnect_status`.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._post(
            f"/emails/vendors/{connection_id}/reconnect",
            cast_to=VendorReconnect,
            body=drop_not_given(
                {
                    "email_account_id": email_account_id,
                    "email_account_ids": email_account_ids,
                }
            ),
            options=options,
        )

    async def vendor_reconnect_status(
        self, connection_id: str, *, options: RequestOptions | None = None
    ) -> VendorReconnect:
        """Report where the last vendor reconnect stands, mailbox by mailbox.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._get(
            f"/emails/vendors/{connection_id}/reconnect",
            cast_to=VendorReconnect,
            options=options,
        )

    async def set_vendor_auto_add(
        self,
        connection_id: str,
        *,
        enabled: bool,
        options: RequestOptions | None = None,
    ) -> VendorConnection:
        """Turn on or off connecting new vendor mailboxes as they appear.

        Requires the ``WRITE_EMAILS`` permission.
        """
        return await self._put(
            f"/emails/vendors/{connection_id}/auto-add",
            cast_to=VendorConnection,
            body={"enabled": enabled},
            options=options,
        )

    async def prepare_graphkit_vendor_link(
        self, *, workspace_id: str, options: RequestOptions | None = None
    ) -> GraphKitPreparedLink:
        """Prepare a link to a GraphKit workspace's mailboxes.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            workspace_id: The GraphKit workspace to link.
        """
        return await self._post(
            "/emails/vendors/graphkit/link/prepare",
            cast_to=GraphKitPreparedLink,
            body={"workspace_id": workspace_id},
            options=options,
        )

    async def complete_graphkit_vendor_link(
        self,
        *,
        session_id: str,
        mailbox_link_account: NotGivenOr[str] = NOT_GIVEN,
        auto_add: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> VendorConnection:
        """Finish a prepared GraphKit mailbox link and save it as a vendor account.

        Requires the ``WRITE_EMAILS`` permission.

        Args:
            session_id: The prepared link's ``session_id``.
            mailbox_link_account: The GraphKit mailbox link account id.
            auto_add: Whether a new connection also imports non-admin addresses
                added later (the server defaults to ``True``). A repeat keeps
                the saved setting.
        """
        return await self._post(
            "/emails/vendors/graphkit/link/complete",
            cast_to=VendorConnection,
            body=drop_not_given(
                {
                    "session_id": session_id,
                    "mailbox_link_account": mailbox_link_account,
                    "auto_add": auto_add,
                }
            ),
            options=options,
        )
