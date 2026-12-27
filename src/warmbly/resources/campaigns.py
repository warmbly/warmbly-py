"""The ``campaigns`` resource: create, configure, and run outreach campaigns.

Maps to the ``/v1/campaigns`` route group, plus the two sibling routes
``/v1/campaigns-overview`` and ``/v1/campaign-template-preview``. Covers the
campaign record itself, its sequence steps, A/B variants and analysis,
attachments, sender pool, advanced deliverability settings, tracking-domain
verification, and the run lifecycle (preflight, test-email, start, stop, logs).

A campaign's schedule can be expressed either as the coarse
``days``/``start_time``/``end_time`` triple or as authoritative per-day
``schedule_windows``; when both are sent, ``schedule_windows`` wins.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import Field

from .._models import BaseModel
from .._pagination import AsyncPaginator, SyncCursorPage
from .._resource import AsyncAPIResource, SyncAPIResource
from .._types import NOT_GIVEN, NotGiven, NotGivenOr, RequestOptions
from .._utils import drop_not_given
from .emails import BulkMailboxResponse
from .forms import CampaignFormStats
from .placement import (
    PlacementMonitorDeleted,
    PlacementMonitorEnvelope,
    _monitor_body,
)
from .templates import WorkspaceCopyResponse

__all__ = [
    "AsyncCampaigns",
    "Campaign",
    "CampaignABAnalysis",
    "CampaignABVariant",
    "CampaignABVariantDeleted",
    "CampaignAIReadiness",
    "CampaignAdvanced",
    "CampaignAttachment",
    "CampaignAttachmentDeleted",
    "CampaignDeleted",
    "CampaignEstimate",
    "CampaignEstimateDay",
    "CampaignEstimateScenario",
    "CampaignEstimateSender",
    "CampaignEstimateWarmup",
    "CampaignForms",
    "CampaignLeadCC",
    "CampaignLeadCCList",
    "CampaignLeadCCSuggestion",
    "CampaignLeadHold",
    "CampaignLeadHoldRead",
    "CampaignLeadHolds",
    "CampaignLeadSupply",
    "CampaignLeadTimezones",
    "CampaignLeadZone",
    "CampaignLog",
    "CampaignMailboxPlan",
    "CampaignMissingField",
    "CampaignOrgAllowance",
    "CampaignPreflight",
    "CampaignReviewChange",
    "CampaignReviewCounts",
    "CampaignReviewLead",
    "CampaignReviewSummary",
    "CampaignReviewWriteResult",
    "CampaignRunState",
    "CampaignSegmentLink",
    "CampaignSegments",
    "CampaignSendLimit",
    "CampaignSendPlan",
    "CampaignSendWindow",
    "CampaignSender",
    "CampaignSenders",
    "CampaignSocialAccounts",
    "CampaignStep",
    "CampaignStepDeleted",
    "CampaignStepIssue",
    "CampaignTemplatePreview",
    "CampaignTestEmail",
    "CampaignTrackingDomainStatus",
    "CampaignWarmupPlacement",
    "Campaigns",
    "CampaignsOverview",
    "ExternalRepliesChanged",
    "LayoutSaved",
    "LeadEmailAIBlock",
    "LeadEmailCopy",
    "LeadEmailFrom",
    "LeadEmailStep",
    "LeadEmails",
    "LeadHold",
    "LeadStepOverride",
    "SenderAction",
    "SenderCampaign",
    "SenderCapacity",
    "SenderDay",
    "SenderDemand",
    "SenderDue",
    "WarmupCopyGroupPlacement",
    "WarmupCopyPlacement",
    "WarmupStepPlacement",
]


class Campaign(BaseModel):
    """An email campaign.

    ``days`` is a weekday bitmask; ``schedule_windows`` supersedes it when
    present. ``senders`` is loaded on demand, not on the list endpoint.

    ``kind`` is retired: current servers no longer return it (one-time emails
    were removed), so it is ``None`` on a fresh response. A ``continuous``
    campaign that runs out of leads stays active and waits for more instead of
    finishing, with ``idle_since`` set while it waits.

    ``timezone`` is empty when the campaign follows the workspace timezone;
    ``effective_timezone`` is the zone in use either way. ``timezone_mode`` is
    whose clock the sending windows are read on: ``campaign`` (the campaign's
    timezone) or ``recipient`` (each lead's own, falling back to the
    campaign's). ``warmup_graduation`` holds mailboxes whose warmup is running
    to the reply-earned ceiling in this campaign.
    ``follow_up_sender`` is which mailbox a lead's follow-ups leave from:
    ``same`` (the mailbox that sent the first email), ``same_domain`` (rotate
    among mailboxes on that domain) or ``rotate`` (place each step through the
    campaign's rotation like a first email). ``entry_delay_minutes`` holds a
    contact's first email back that long after they enter the campaign.
    ``review_leads`` holds each new lead until a member approves its first
    email; change it with :meth:`Campaigns.set_review`.

    :meth:`Campaigns.retrieve` also reports ``social_account_ids``, the social
    accounts that run the campaign's social steps, and
    ``social_missing_handle_count``, how many of its leads lack a handle those
    steps need. Both are ``None`` on list rows and on an instance without the
    social add-on.

    ``stop_on_company_reply`` also stops a lead when someone else on its
    email domain writes to a mailbox that emailed the lead. ``step_order_locked``
    is ``True`` once the campaign has sent or reserved a step, so its steps
    can no longer be reordered (``step_order_started``). Only
    :meth:`Campaigns.retrieve` reports it, and it is ``None`` when the server
    could not read it. It does not cover a running campaign, which refuses a
    reorder with ``step_order_campaign_active`` either way.

    ``priority`` (``high``, ``normal`` or ``low``), ``allocation_mode``
    (``smart``, ``weighted`` or ``reserved``), ``allocation_weight`` and
    ``reserved_slots`` decide the campaign's share of a mailbox it has in
    common with other campaigns; :meth:`Campaigns.sender_capacity` shows the
    result. ``exclude_contacted`` skips contacts another campaign already
    reached, and ``max_per_company`` caps how many people at one company are
    reached (``0`` is no cap). ``esp_rules`` maps a recipient provider to its
    rule, over ``esp_match_mode``.
    """

    id: str
    user_id: str | None = None
    organization_id: str | None = None
    name: str | None = None
    description: str | None = None
    status: str | None = None
    kind: str | None = None
    stop_on_reply: bool | None = None
    stop_on_meeting: bool | None = None
    stop_on_company_reply: bool | None = None
    exclude_contacted: bool | None = None
    max_per_company: int | None = None
    priority: str | None = None
    allocation_mode: str | None = None
    allocation_weight: int | None = None
    reserved_slots: int | None = None
    open_tracking: bool | None = None
    link_tracking: bool | None = None
    text_only: bool | None = None
    daily_limit: int | None = None
    unsubscribe_header: bool | None = None
    risky_emails: bool | None = None
    unsubscribe_mode: str | None = None
    cc: Sequence[str] = []
    bcc: Sequence[str] = []
    start_date: str | None = None
    end_date: str | None = None
    timezone: str | None = None
    effective_timezone: str | None = None
    timezone_mode: str | None = None
    days: int | None = None
    start_time: str | None = None
    end_time: str | None = None
    schedule_windows: dict[str, Any] | None = None
    email_tags: Sequence[str] = []
    folders: Sequence[str] = []
    contact_order_by: str | None = None
    contact_order_dir: str | None = None
    contact_order_field: str | None = None
    sender_strategy: str | None = None
    rotation_mode: str | None = None
    follow_up_sender: str | None = None
    senders: Sequence[dict[str, Any]] = []
    ramp_enabled: bool | None = None
    ramp_start: int | None = None
    ramp_increment: int | None = None
    ramp_ceiling: int | None = None
    ramp_level: int | None = None
    ramp_level_date: str | None = None
    warmup_graduation: bool | None = None
    review_leads: bool | None = None
    esp_match_mode: str | None = None
    esp_rules: dict[str, dict[str, Any]] | None = None
    max_new_leads_per_day: int | None = None
    prioritize_new_leads: bool | None = None
    entry_delay_minutes: int | None = None
    continuous: bool | None = None
    idle_since: str | None = None
    guardrail_enabled: bool | None = None
    guardrail_bounce_rate_max: float | None = None
    guardrail_complaint_rate_max: float | None = None
    guardrail_reply_rate_min: float | None = None
    guardrail_min_sample: int | None = None
    guardrail_window_days: int | None = None
    guardrail_tripped_at: str | None = None
    guardrail_reason: str | None = None
    tracking_domain: str | None = None
    tracking_domain_verified: bool | None = None
    tracking_domain_verified_at: str | None = None
    utm_tracking: bool | None = None
    utm_source: str | None = None
    utm_medium: str | None = None
    utm_campaign: str | None = None
    last_status_change_at: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    social_account_ids: Sequence[str] | None = None
    social_missing_handle_count: int | None = None
    step_order_locked: bool | None = None


class CampaignDeleted(BaseModel):
    """The result of deleting a campaign (``204 No Content``)."""

    id: str | None = None
    deleted: bool | None = None


class CampaignsOverview(BaseModel):
    """Status-bucket counts and per-folder totals for the campaigns browser.

    ``one_time`` is retired and no longer returned by current servers.
    """

    total: int | None = None
    active: int | None = None
    paused: int | None = None
    draft: int | None = None
    completed: int | None = None
    one_time: int | None = None  # retired: no longer returned
    folders: Sequence[dict[str, Any]] = []


class CampaignRunState(BaseModel):
    """The result of starting or stopping a campaign.

    ``waiting_for_leads`` is ``True`` when a continuous campaign started with
    nothing left to send: it is active and idle, waiting for leads, rather than
    sending. Only :meth:`Campaigns.start` reports it.
    """

    status: str | None = None
    waiting_for_leads: bool | None = None


class CampaignAdvanced(BaseModel):
    """A campaign's per-campaign overrides of the org's outreach settings.

    ``overrides`` mirrors the organization-level settings tree exposed by
    ``client.outreach.settings()``; anything absent falls back to the org
    default.
    """

    campaign_id: str | None = None
    overrides: dict[str, Any] | None = None
    updated_at: str | None = None


class CampaignStep(BaseModel):
    """A single step in a campaign's sending sequence.

    ``kind`` distinguishes an email step from a non-email action step, whose
    behaviour lives in ``action``. ``wait_after`` is the delay, in days, before
    the *next* step fires. ``thread_reply`` sends the step as a reply in the
    contact's existing conversation instead of opening a new one.
    """

    id: str
    name: str | None = None
    subject: str | None = None
    body_plain: str | None = None
    body_html: str | None = None
    body_sync: bool | None = None
    body_code: bool | None = None
    thread_reply: bool | None = None
    wait_after: int | None = None
    position: int | None = None
    x: float | None = None
    y: float | None = None
    kind: str | None = None
    action: dict[str, Any] | None = None
    conditions: dict[str, Any] | None = None
    created_at: str | None = None
    updated_at: str | None = None


class CampaignStepDeleted(BaseModel):
    """The result of deleting a sequence step."""

    id: str | None = None
    deleted: bool | None = None


class LayoutSaved(BaseModel):
    """The acknowledgement of a cosmetic node-position save."""

    ok: bool | None = None


class CampaignABVariant(BaseModel):
    """An A/B test variant attached to a campaign step."""

    id: str
    campaign_id: str | None = None
    step_id: str | None = None
    name: str | None = None
    weight: int | None = None
    subject: str | None = None
    body_html: str | None = None
    body_plain: str | None = None
    is_control: bool | None = None
    is_active: bool | None = None
    metadata: dict[str, Any] | None = None
    created_at: str | None = None
    updated_at: str | None = None


class CampaignABVariantDeleted(BaseModel):
    """The result of deleting an A/B variant (``204 No Content``)."""

    id: str | None = None
    deleted: bool | None = None


class CampaignABAnalysis(BaseModel):
    """Aggregated performance across a campaign's A/B variants (permissive)."""

    campaign_id: str | None = None
    variants: Sequence[dict[str, Any]] = []
    winner: str | None = None
    confidence: float | None = None


class CampaignAttachment(BaseModel):
    """A file attached to a campaign, or to one of its steps.

    ``url`` is a presigned download link and expires; re-list to refresh it.
    """

    id: str
    campaign_id: str | None = None
    step_id: str | None = None
    filename: str | None = None
    mime_type: str | None = None
    size: int | None = None
    url: str | None = None
    created_at: str | None = None


class CampaignAttachmentDeleted(BaseModel):
    """The result of deleting an attachment (``204 No Content``)."""

    id: str | None = None
    deleted: bool | None = None


class CampaignPreflight(BaseModel):
    """The readiness report produced before launching (permissive)."""

    campaign_id: str | None = None
    ready: bool | None = None
    checks: Sequence[dict[str, Any]] = []
    warnings: Sequence[dict[str, Any]] = []
    errors: Sequence[dict[str, Any]] = []


class CampaignTestEmail(BaseModel):
    """The result of sending a test email for a campaign step."""

    message: str | None = None
    recipient: str | None = None
    subject: str | None = None
    account_id: str | None = None
    step_id: str | None = None
    contact_id: str | None = None


class CampaignLog(BaseModel):
    """A single activity-log entry for a campaign.

    ``event_type`` names what happened and ``metadata`` carries the specifics
    of that kind of entry.
    """

    id: str
    campaign_id: str | None = None
    event_type: str | None = None
    message: str | None = None
    metadata: dict[str, Any] | None = None
    created_at: str | None = None


class CampaignSender(BaseModel):
    """One mailbox in a campaign's sender pool."""

    email_account_id: str | None = None
    weight: int | None = None
    enabled: bool | None = None
    last_sent_at: str | None = None


class CampaignSenders(BaseModel):
    """A campaign's full sender pool."""

    data: Sequence[CampaignSender] = []


class CampaignTrackingDomainStatus(BaseModel):
    """The tracking-domain configuration and verification state."""

    tracking_domain: str | None = None
    tracking_domain_verified: bool | None = None
    tracking_domain_verified_at: str | None = None


class CampaignTemplatePreview(BaseModel):
    """A template rendered exactly as the send path would render it.

    ``errors`` carries template parse failures and ``unresolved`` the merge
    tokens that had no value, so a composer can flag both inline. ``from_``
    is the ``{"name", "email"}`` sender as recipients see it, present when an
    ``account_id`` was given, and ``attachments`` the files this send would
    carry, present when a ``campaign_id`` was.

    ``ai_blocks`` lists the copy's AI blocks and whether this contact's copy
    is written. ``lead`` is ``True`` when the contact is a lead of the
    campaign and a ``step_id`` was given, and ``personalized`` when that lead
    has their own copy of the step. With ``saved_copy``, ``variant_id`` names
    the A/B arm rendered and ``missing`` the standard fields the contact
    lacks. The API leaves all of these out when empty or false.
    """

    subject: str | None = None
    body_html: str | None = None
    body_plain: str | None = None
    from_: dict[str, Any] | None = Field(default=None, alias="from")
    attachments: Sequence[dict[str, Any]] = []
    errors: Sequence[str] = []
    unresolved: Sequence[str] = []
    ai_blocks: Sequence[LeadEmailAIBlock] = []
    lead: bool | None = None
    personalized: bool | None = None
    saved_copy: bool | None = None
    variant_id: str | None = None
    missing: Sequence[str] = []


class CampaignEstimateScenario(BaseModel):
    """A change and the finish it would bring.

    ``kind`` is ``replies``, ``more_mailboxes`` or ``every_day``; ``value`` is
    the change's own figure (reply percent assumed, mailboxes added, or sending
    days a week).
    """

    kind: str | None = None
    value: int | None = None
    finish_at: str | None = None


class CampaignEstimateWarmup(BaseModel):
    """The warmup traffic running beside the campaign."""

    mailboxes: int | None = None
    per_day: int | None = None
    per_day_without: int | None = None
    reply_rate: int | None = None


class CampaignEstimateDay(BaseModel):
    """One calendar day of the projection."""

    date: str | None = None
    sending_day: bool | None = None
    capacity: int | None = None
    sends: int | None = None
    first_emails: int | None = None
    follow_ups: int | None = None
    warmup: int | None = None


class CampaignEstimateSender(BaseModel):
    """One pool mailbox's part in the projection.

    ``state`` is ``ready``, ``ramping``, ``throttled``, ``health_hold``,
    ``domain_auth``, ``resting``, ``no_worker``, ``send_recovery``,
    ``send_cooldown`` or ``send_authority``.
    """

    id: str | None = None
    email: str | None = None
    provider: str | None = None
    state: str | None = None
    first_day_cap: int | None = None
    steady_cap: int | None = None
    warmup_per_day: int | None = None
    warmup_without: int | None = None
    full_cap_at: str | None = None


class CampaignEstimate(BaseModel):
    """A projection of an audience against a sender pool. Nothing is written.

    ``daily_capacity`` is the pool's per-day ceiling under the campaign limit
    today and ``remaining_today`` subtracts what those mailboxes already sent.
    ``sending_days`` and ``estimated_finish_at`` are ``None`` when the pool has
    no capacity or the horizon is passed. ``steps`` is how many emails each
    contact receives and ``total_sends`` is recipients times steps.
    ``steady_capacity`` is the capacity once every mailbox has graduated from
    warmup and ``full_capacity_at`` the first day it gets there. ``bottleneck``
    names the clamp costing the most sends on the first sending day
    (``campaign_limit``, ``campaign_ramp``, ``warmup_graduation``,
    ``spacing``, ``other_campaigns``, ``health``, ``held``, ``workspace_risk``,
    ``org_daily_limit`` or ``sending_behavior``), empty when the mailboxes' own
    caps are the limit.
    """

    recipients: int | None = None
    mailboxes: int | None = None
    daily_capacity: int | None = None
    remaining_today: int | None = None
    sending_days: int | None = None
    estimated_finish_at: str | None = None
    steps: int | None = None
    total_sends: int | None = None
    first_touch_finish_at: str | None = None
    steady_capacity: int | None = None
    full_capacity_at: str | None = None
    ramping: int | None = None
    held: int | None = None
    warmup: CampaignEstimateWarmup | None = None
    other_campaigns_per_day: int | None = None
    bottleneck: str | None = None
    timeline: Sequence[CampaignEstimateDay] = []
    senders: Sequence[CampaignEstimateSender] = []
    scenarios: Sequence[CampaignEstimateScenario] = []


class CampaignSegmentLink(BaseModel):
    """One segment linked to a campaign, with live counts.

    ``contact_count`` is the segment's size now, ``lead_count`` how many of
    those are already leads of the campaign, and ``held_out_count`` how many
    are deliberately kept out.
    """

    segment_id: str | None = None
    name: str | None = None
    color: str | None = None
    description: str | None = None
    contact_count: int | None = None
    lead_count: int | None = None
    held_out_count: int | None = None
    linked_at: str | None = None


class CampaignSegments(BaseModel):
    """A campaign's linked segments.

    ``added`` is how many new leads the last replace enrolled; it is ``None``
    when simply reading the set.
    """

    data: Sequence[CampaignSegmentLink] = []
    added: int | None = None


class CampaignSocialAccounts(BaseModel):
    """The social accounts that run a campaign's social steps."""

    account_ids: Sequence[str] = []


class CampaignForms(BaseModel):
    """How the forms linked from a campaign performed for its recipients."""

    data: Sequence[CampaignFormStats] = []


class LeadHold(BaseModel):
    """A pause on one lead's flow inside one campaign.

    ``until`` is ``None`` for a hold with no end, which only a resume lifts.
    ``source`` is ``manual``, ``out_of_office``, ``inbox_tagging``, ``crm``,
    ``cc`` (the contact is copied on another lead's thread in the campaign) or
    ``review`` (waiting for a member to approve it in a review campaign; only
    an approval or turning review off lifts it). An effective read can also
    answer ``send_recovery``, while a step's send has not been confirmed yet;
    it clears on its own.
    """

    since: str | None = None
    until: str | None = None
    reason: str | None = None
    source: str | None = None


class CampaignLeadHold(BaseModel):
    """A lead's hold state. ``hold`` is ``None`` when the lead is not held."""

    campaign_id: str | None = None
    contact_id: str | None = None
    hold: LeadHold | None = None


class CampaignLeadHoldRead(BaseModel):
    """One contact's row in :class:`CampaignLeadHolds`.

    ``lead`` is ``False`` when the contact is not a lead of the campaign, and
    ``hold`` is ``None`` when the lead is not held.
    """

    contact_id: str | None = None
    lead: bool | None = None
    hold: LeadHold | None = None


class CampaignLeadHolds(BaseModel):
    """The effective holds of many leads, from :meth:`Campaigns.bulk_lead_holds`."""

    campaign_id: str | None = None
    results: Sequence[CampaignLeadHoldRead] = []


class ExternalRepliesChanged(BaseModel):
    """How many external reply records a call wrote or undid."""

    changed: int | None = None


class CampaignLeadCC(BaseModel):
    """A contact copied on every email one campaign sends one lead.

    ``status`` says whether the next email copies them: ``active`` is copied;
    ``unsubscribed``, ``bounced`` and ``undeliverable`` are left off.
    """

    contact_id: str
    email: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    company: str | None = None
    status: str | None = None
    bounced_at: str | None = None


class CampaignLeadCCList(BaseModel):
    """The contacts copied on one lead (the result of a read or a replace)."""

    campaign_id: str | None = None
    contact_id: str | None = None
    cc: Sequence[CampaignLeadCC] = []


class CampaignLeadCCSuggestion(BaseModel):
    """A contact who looks like a colleague of the lead.

    ``reason`` is ``company`` when the company names match and ``domain`` when
    only the email domain does.
    """

    contact_id: str
    email: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    company: str | None = None
    reason: str | None = None


class CampaignSendLimit(BaseModel):
    """One clamp in the send-plan waterfall.

    ``kind`` is a stable string such as ``campaign_daily_limit``,
    ``campaign_ramp``, ``warmup_graduation``, ``workspace_risk``,
    ``domain_auth``, ``other_campaigns``, ``sending_window``, ``org_daily_limit``,
    ``new_lead_cap`` or ``leads``. ``emails`` is how many of today's sends it
    removed and ``mailboxes`` how many pool mailboxes it touched.
    """

    kind: str | None = None
    emails: int | None = None
    mailboxes: int | None = None


class CampaignSendWindow(BaseModel):
    """The campaign's calendar for today, in the campaign's timezone."""

    sending_day: bool | None = None
    open_now: bool | None = None
    opens_at: str | None = None
    closes_at: str | None = None
    minutes_left: int | None = None
    starts_at: str | None = None
    ends_at: str | None = None


class CampaignLeadSupply(BaseModel):
    """How many leads are due to be sent to, and how many are waiting.

    ``waiting_on_provider_limit`` counts leads past today's ``daily_limit``
    for their email provider under the campaign's ``esp_rules``.
    """

    due_now: int | None = None
    due_later_today: int | None = None
    new_leads_due_today: int | None = None
    waiting_on_step: int | None = None
    waiting_on_condition: int | None = None
    held: int | None = None
    waiting_on_sender: int | None = None
    waiting_on_provider_limit: int | None = None
    new_leads_started_today: int | None = None
    max_new_leads_per_day: int | None = None
    next_due_at: str | None = None


class SenderDue(BaseModel):
    """How many steps in total are due by ``at``."""

    at: str | None = None
    through: int | None = None


class SenderDemand(BaseModel):
    """What a campaign wants from one mailbox today, before other campaigns'
    shares are taken out.

    The schedules are present only when steps fall due at several times.
    """

    room: int | None = None
    follow_ups: int | None = None
    new_leads: int | None = None
    follow_at: str | None = None
    new_at: str | None = None
    follow_schedule: Sequence[SenderDue] = []
    new_schedule: Sequence[SenderDue] = []


class CampaignMailboxPlan(BaseModel):
    """One mailbox's day on a campaign.

    ``limited_by`` names the clamp that set ``cap_today``. ``state`` is why the
    mailbox is or is not sending now: ``sending``, ``budget_spent``,
    ``hours_closed``, ``no_working_day``, ``domain_auth``, ``resting``,
    ``health_hold``, ``cloud_status_hold``, ``send_recovery``,
    ``send_cooldown``, ``send_authority``, ``window_closed`` or ``no_worker``.
    ``graduation`` is set while warmup graduation holds the mailbox below its
    own cap; its ``days_to_full_cap`` is ``-1`` when no date is known.
    """

    id: str
    email: str | None = None
    provider: str | None = None
    configured_cap: int | None = None
    cap_today: int | None = None
    limited_by: str | None = None
    sent_today: int | None = None
    sent_by_other_campaigns: int | None = None
    expected_remaining: int | None = None
    state: str | None = None
    reopens_at: str | None = None
    health: str | None = None
    min_gap_seconds: int | None = None
    graduation: dict[str, Any] | None = None
    demand: SenderDemand | None = None


class SenderCampaign(BaseModel):
    """One campaign's share of a mailbox's day.

    ``expected_today`` includes what was already sent.
    ``previous_expected_today`` is the same figure under the saved settings,
    so comparing the two shows what a previewed change would do.
    """

    campaign_id: str | None = None
    name: str | None = None
    priority: str | None = None
    allocation_mode: str | None = None
    allocation_weight: int | None = None
    reserved_slots: int | None = None
    sent_today: int | None = None
    expected_today: int | None = None
    previous_expected_today: int | None = None
    remaining: int | None = None
    follow_ups: int | None = None
    reason: str | None = None
    next_at: str | None = None


class SenderAction(BaseModel):
    """One estimated upcoming send: ``action`` is ``follow_up`` or ``new_lead``."""

    campaign_id: str | None = None
    name: str | None = None
    action: str | None = None
    at: str | None = None


class SenderDay(BaseModel):
    """How one mailbox's day is shared between the campaigns using it.

    ``daily_cap`` is the mailbox's configured campaign cap. ``queue`` lists
    the next estimated sends, up to ten.
    """

    account_id: str | None = None
    email: str | None = None
    daily_cap: int | None = None
    sent_today: int | None = None
    remaining: int | None = None
    warmup_sent: int | None = None
    reason: str | None = None
    campaigns: Sequence[SenderCampaign] = []
    queue: Sequence[SenderAction] = []


class SenderCapacity(BaseModel):
    """The day of each mailbox asked about, from :meth:`Campaigns.sender_capacity`."""

    senders: Sequence[SenderDay] = []


class CampaignOrgAllowance(BaseModel):
    """The workspace's plan-level daily campaign limit."""

    daily_limit: int | None = None
    sent_today: int | None = None
    remaining: int | None = None


class CampaignSendPlan(BaseModel):
    """What a campaign will send today and why that number is what it is.

    The figures add up: ``configured_ceiling`` minus every ``limits`` entry
    minus ``sent_today`` equals ``expected_remaining``. ``bottleneck`` names
    the limit deciding ``projected_today`` (``budget_spent`` when the day is
    simply used). ``stale`` is ``True`` when the plan was served from a snapshot
    the campaign has since outrun; a fresh one follows within moments.
    ``organization`` is absent when the plan is unlimited.
    """

    campaign_id: str | None = None
    status: str | None = None
    day: str | None = None
    timezone: str | None = None
    computed_at: str | None = None
    stale: bool | None = None
    configured_ceiling: int | None = None
    projected_today: int | None = None
    sent_today: int | None = None
    expected_remaining: int | None = None
    bottleneck: str | None = None
    limits: Sequence[CampaignSendLimit] = []
    window: CampaignSendWindow | None = None
    leads: CampaignLeadSupply | None = None
    mailboxes: Sequence[CampaignMailboxPlan] = []
    organization: CampaignOrgAllowance | None = None
    next_wake_at: str | None = None


class WarmupCopyPlacement(BaseModel):
    """Where warmup threads opened with a piece of copy landed.

    ``sent`` counts every dispatched opening; ``reported`` the sends whose
    recipient filed a receipt. The landing rates are read over ``reported``.
    """

    sent: int | None = None
    reported: int | None = None
    inbox: int | None = None
    tabs: int | None = None
    spam: int | None = None
    rescued: int | None = None


class WarmupCopyGroupPlacement(WarmupCopyPlacement):
    """:class:`WarmupCopyPlacement` for one recipient group: ``google``
    (Google Workspace) or ``microsoft`` (Microsoft 365)."""

    group: str | None = None


class WarmupStepPlacement(BaseModel):
    """Where one arm of a campaign step landed in warmup.

    ``variant_id`` is ``None`` for the step's own copy and set for an A/B
    variant.
    """

    sequence_id: str | None = None
    variant_id: str | None = None
    placement: WarmupCopyPlacement | None = None
    by_group: Sequence[WarmupCopyGroupPlacement] = []


class CampaignWarmupPlacement(BaseModel):
    """Where each arm of a campaign's opening steps landed when warmup carried
    it. Only arms warmup carried are listed; ``days`` is the lookback window
    (30)."""

    data: Sequence[WarmupStepPlacement] = []
    days: int | None = None


class CampaignLeadZone(BaseModel):
    """One timezone and how many of the campaign's leads are in it.

    ``country`` is the zone's country code, empty for UTC and fixed offsets.
    """

    timezone: str | None = None
    country: str | None = None
    leads: int | None = None


class CampaignLeadTimezones(BaseModel):
    """Where a campaign's leads are, by the timezone their records resolve to.

    ``timezone`` is the campaign's own clock, the one a lead with no known
    timezone is sent on. ``unknown`` counts the leads nothing on the record
    places; ``resolving`` counts leads whose record changed and has not been
    read again yet (they are counted under their previous answer meanwhile).
    ``zones`` is ordered by lead count, largest first.
    """

    campaign_id: str
    timezone_mode: str | None = None
    timezone: str | None = None
    total: int | None = None
    unknown: int | None = None
    resolving: int | None = None
    zones: Sequence[CampaignLeadZone] = []


class CampaignReviewLead(BaseModel):
    """One lead on a campaign's review list.

    ``status`` is ``waiting`` (held for review; nothing goes out until it is
    approved), ``ready`` (not emailed yet and nothing keeps it from
    starting), ``held`` (not emailed yet and paused for another reason) or
    ``started`` (emailed, or a send is in flight). ``personalized`` counts the
    steps that carry this lead's own copy. ``missing`` names the fields the
    campaign's emails print that this lead has empty (``FirstName``,
    ``LastName``, ``Company``, ``Phone``).
    """

    contact_id: str
    email: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    company: str | None = None
    status: str | None = None
    hold: LeadHold | None = None
    personalized: int | None = None
    missing: Sequence[str] = []
    added_at: str | None = None


class CampaignReviewCounts(BaseModel):
    """How a campaign's leads split by review state."""

    total: int | None = None
    waiting: int | None = None
    ready: int | None = None
    held: int | None = None
    started: int | None = None
    personalized: int | None = None


class CampaignMissingField(BaseModel):
    """A field the emails print that ``leads`` unstarted leads have empty."""

    field: str | None = None
    leads: int | None = None


class CampaignAIReadiness(BaseModel):
    """How much of the first email's AI copy is written ahead.

    ``blocks`` is how many AI blocks the first email has. ``written`` counts
    unstarted leads whose first email has every block written, ``pending``
    those with at least one still to write. ``estimated_cost_usd`` is about
    what writing the pending blocks costs. ``auto`` is ``True`` while the
    instance writes them on its own (an active campaign with AI available).
    """

    step_id: str | None = None
    blocks: int | None = None
    written: int | None = None
    pending: int | None = None
    estimated_cost_usd: float | None = None
    auto: bool | None = None


class CampaignStepIssue(BaseModel):
    """An email step whose copy does not render as written."""

    step_id: str | None = None
    position: int | None = None
    message: str | None = None


class CampaignReviewSummary(BaseModel):
    """A campaign's readiness report, as the dashboard's Review tab shows it.

    ``undeliverable`` counts leads whose address verification rejected and
    ``unsubscribed`` those who opted out (sending skips them).
    ``template_errors`` names email steps whose copy does not render.
    """

    campaign_id: str
    review_leads: bool | None = None
    counts: CampaignReviewCounts | None = None
    missing: Sequence[CampaignMissingField] = []
    undeliverable: int | None = None
    unsubscribed: int | None = None
    ai: CampaignAIReadiness | None = None
    template_errors: Sequence[CampaignStepIssue] = []


class CampaignReviewChange(BaseModel):
    """How many leads a review write moved.

    ``held`` counts leads put into review, ``released`` leads approved.
    """

    campaign_id: str
    review_leads: bool | None = None
    held: int | None = None
    released: int | None = None


class CampaignReviewWriteResult(BaseModel):
    """One pass of writing AI copy ahead for several leads.

    ``remaining`` counts leads in the request's scope still to write after
    this pass. ``stopped`` names why the pass ended early
    (``insufficient_credits`` or ``usage_cap_exceeded``). Send ``next`` as
    ``after`` on the following pass, so leads that failed are not retried in
    a loop.
    """

    written: int | None = None
    failed: int | None = None
    remaining: int | None = None
    stopped: str | None = None
    next: str | None = None


class LeadEmailCopy(BaseModel):
    """A subject and body, as a lead's own copy or the template it renders from."""

    subject: str | None = None
    body_html: str | None = None
    body_plain: str | None = None


class LeadEmailAIBlock(BaseModel):
    """One AI block in a step, and whether its copy is written yet."""

    id: str | None = None
    name: str | None = None
    written: bool | None = None


class LeadEmailFrom(BaseModel):
    """The mailbox a lead's emails go out from."""

    name: str | None = None
    email: str | None = None


class LeadEmailStep(BaseModel):
    """One email step rendered for one lead, as it will be sent.

    ``source`` is the template this lead's copy renders from: their own copy,
    the A/B arm drawn for them, or the step's. ``threaded`` is a follow-up
    that replies in the lead's thread. ``personalized`` is ``True`` when the
    lead has their own copy, and ``step_changed`` when the shared copy was
    edited after it. ``variant_id`` is the A/B variant this lead gets.
    """

    step_id: str
    position: int | None = None
    name: str | None = None
    subject: str | None = None
    body_html: str | None = None
    body_plain: str | None = None
    source: LeadEmailCopy | None = None
    threaded: bool | None = None
    personalized: bool | None = None
    edited_at: str | None = None
    step_changed: bool | None = None
    variant_id: str | None = None
    ai_blocks: Sequence[LeadEmailAIBlock] = []
    missing: Sequence[str] = []
    errors: Sequence[str] = []
    sent: bool | None = None
    sent_at: str | None = None


class LeadEmails(BaseModel):
    """Every email step of a campaign rendered for one lead."""

    campaign_id: str
    lead: CampaignReviewLead | None = None
    from_: LeadEmailFrom | None = Field(default=None, alias="from")
    steps: Sequence[LeadEmailStep] = []


class LeadStepOverride(BaseModel):
    """One lead's own copy of one email step."""

    campaign_id: str
    contact_id: str | None = None
    step_id: str | None = None
    subject: str | None = None
    body_html: str | None = None
    body_plain: str | None = None
    edited_by: str | None = None
    updated_at: str | None = None


def _campaign_body(
    *,
    for_create: bool = False,
    name: NotGivenOr[str] = NOT_GIVEN,
    description: NotGivenOr[str] = NOT_GIVEN,
    status: NotGivenOr[str] = NOT_GIVEN,
    kind: NotGivenOr[str] = NOT_GIVEN,
    stop_on_reply: NotGivenOr[bool] = NOT_GIVEN,
    stop_on_meeting: NotGivenOr[bool] = NOT_GIVEN,
    stop_on_company_reply: NotGivenOr[bool] = NOT_GIVEN,
    exclude_contacted: NotGivenOr[bool] = NOT_GIVEN,
    max_per_company: NotGivenOr[int] = NOT_GIVEN,
    priority: NotGivenOr[str] = NOT_GIVEN,
    allocation_mode: NotGivenOr[str] = NOT_GIVEN,
    allocation_weight: NotGivenOr[int] = NOT_GIVEN,
    reserved_slots: NotGivenOr[int] = NOT_GIVEN,
    open_tracking: NotGivenOr[bool] = NOT_GIVEN,
    link_tracking: NotGivenOr[bool] = NOT_GIVEN,
    text_only: NotGivenOr[bool] = NOT_GIVEN,
    daily_limit: NotGivenOr[int] = NOT_GIVEN,
    unsubscribe_header: NotGivenOr[bool] = NOT_GIVEN,
    risky_emails: NotGivenOr[bool] = NOT_GIVEN,
    unsubscribe_mode: NotGivenOr[str] = NOT_GIVEN,
    cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
    bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
    start_date: NotGivenOr[str] = NOT_GIVEN,
    end_date: NotGivenOr[str] = NOT_GIVEN,
    timezone: NotGivenOr[str] = NOT_GIVEN,
    timezone_mode: NotGivenOr[str] = NOT_GIVEN,
    days: NotGivenOr[int] = NOT_GIVEN,
    start_time: NotGivenOr[str] = NOT_GIVEN,
    end_time: NotGivenOr[str] = NOT_GIVEN,
    schedule_windows: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
    email_tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
    folders: NotGivenOr[Sequence[str]] = NOT_GIVEN,
    contact_order_by: NotGivenOr[str] = NOT_GIVEN,
    contact_order_dir: NotGivenOr[str] = NOT_GIVEN,
    contact_order_field: NotGivenOr[str] = NOT_GIVEN,
    sender_strategy: NotGivenOr[str] = NOT_GIVEN,
    rotation_mode: NotGivenOr[str] = NOT_GIVEN,
    follow_up_sender: NotGivenOr[str] = NOT_GIVEN,
    ramp_enabled: NotGivenOr[bool] = NOT_GIVEN,
    ramp_start: NotGivenOr[int] = NOT_GIVEN,
    ramp_increment: NotGivenOr[int] = NOT_GIVEN,
    ramp_ceiling: NotGivenOr[int] = NOT_GIVEN,
    warmup_graduation: NotGivenOr[bool] = NOT_GIVEN,
    esp_match_mode: NotGivenOr[str] = NOT_GIVEN,
    esp_rules: NotGivenOr[Mapping[str, Mapping[str, Any]]] = NOT_GIVEN,
    max_new_leads_per_day: NotGivenOr[int] = NOT_GIVEN,
    prioritize_new_leads: NotGivenOr[bool] = NOT_GIVEN,
    entry_delay_minutes: NotGivenOr[int] = NOT_GIVEN,
    continuous: NotGivenOr[bool] = NOT_GIVEN,
    tracking_domain: NotGivenOr[str] = NOT_GIVEN,
    utm_tracking: NotGivenOr[bool] = NOT_GIVEN,
    utm_source: NotGivenOr[str] = NOT_GIVEN,
    utm_medium: NotGivenOr[str] = NOT_GIVEN,
    utm_campaign: NotGivenOr[str] = NOT_GIVEN,
    guardrail_enabled: NotGivenOr[bool] = NOT_GIVEN,
    guardrail_bounce_rate_max: NotGivenOr[float] = NOT_GIVEN,
    guardrail_complaint_rate_max: NotGivenOr[float] = NOT_GIVEN,
    guardrail_reply_rate_min: NotGivenOr[float] = NOT_GIVEN,
    guardrail_min_sample: NotGivenOr[int] = NOT_GIVEN,
    guardrail_window_days: NotGivenOr[int] = NOT_GIVEN,
    steps: NotGivenOr[Sequence[Mapping[str, Any]]] = NOT_GIVEN,
    variants: NotGivenOr[Sequence[Mapping[str, Any]]] = NOT_GIVEN,
    senders: NotGivenOr[Sequence[Mapping[str, Any]]] = NOT_GIVEN,
    advanced_overrides: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
) -> dict[str, Any]:
    """Build the create/update campaign body.

    The two bodies differ in one place: create names the tag and folder lists
    ``email_tag_ids`` / ``folder_ids``, update names them ``email_tags`` /
    ``folders``. *for_create* picks the pair, so a caller never has to.
    """
    return drop_not_given(
        {
            "name": name,
            "description": description,
            "status": status,
            "kind": kind,
            "stop_on_reply": stop_on_reply,
            "stop_on_meeting": stop_on_meeting,
            "stop_on_company_reply": stop_on_company_reply,
            "exclude_contacted": exclude_contacted,
            "max_per_company": max_per_company,
            "priority": priority,
            "allocation_mode": allocation_mode,
            "allocation_weight": allocation_weight,
            "reserved_slots": reserved_slots,
            "open_tracking": open_tracking,
            "link_tracking": link_tracking,
            "text_only": text_only,
            "daily_limit": daily_limit,
            "unsubscribe_header": unsubscribe_header,
            "risky_emails": risky_emails,
            "unsubscribe_mode": unsubscribe_mode,
            "cc": cc,
            "bcc": bcc,
            "start_date": start_date,
            "end_date": end_date,
            "timezone": timezone,
            "timezone_mode": timezone_mode,
            "days": days,
            "start_time": start_time,
            "end_time": end_time,
            "schedule_windows": schedule_windows,
            "email_tag_ids" if for_create else "email_tags": email_tags,
            "folder_ids" if for_create else "folders": folders,
            "contact_order_by": contact_order_by,
            "contact_order_dir": contact_order_dir,
            "contact_order_field": contact_order_field,
            "sender_strategy": sender_strategy,
            "rotation_mode": rotation_mode,
            "follow_up_sender": follow_up_sender,
            "ramp_enabled": ramp_enabled,
            "ramp_start": ramp_start,
            "ramp_increment": ramp_increment,
            "ramp_ceiling": ramp_ceiling,
            "warmup_graduation": warmup_graduation,
            "esp_match_mode": esp_match_mode,
            "esp_rules": esp_rules,
            "max_new_leads_per_day": max_new_leads_per_day,
            "prioritize_new_leads": prioritize_new_leads,
            "entry_delay_minutes": entry_delay_minutes,
            "continuous": continuous,
            "tracking_domain": tracking_domain,
            "utm_tracking": utm_tracking,
            "utm_source": utm_source,
            "utm_medium": utm_medium,
            "utm_campaign": utm_campaign,
            "guardrail_enabled": guardrail_enabled,
            "guardrail_bounce_rate_max": guardrail_bounce_rate_max,
            "guardrail_complaint_rate_max": guardrail_complaint_rate_max,
            "guardrail_reply_rate_min": guardrail_reply_rate_min,
            "guardrail_min_sample": guardrail_min_sample,
            "guardrail_window_days": guardrail_window_days,
            "steps": steps,
            "variants": variants,
            "senders": senders,
            "advanced_overrides": advanced_overrides,
        }
    )


def _hold_body(hold: LeadHold | Mapping[str, Any]) -> dict[str, Any]:
    """A reviewed hold as the API reads it back: only the fields it carried."""
    if not isinstance(hold, LeadHold):
        return dict(hold)
    fields = {
        "since": hold.since,
        "until": hold.until,
        "reason": hold.reason,
        "source": hold.source,
    }
    return {key: value for key, value in fields.items() if value is not None}


def _bulk_hold_body(
    *,
    contact_ids: NotGivenOr[Sequence[str]],
    expected_holds: NotGivenOr[Sequence[CampaignLeadHoldRead | Mapping[str, Any]]],
    until: NotGivenOr[str | None] = NOT_GIVEN,
    reason: NotGivenOr[str] = NOT_GIVEN,
) -> dict[str, Any]:
    body = drop_not_given({"until": until, "reason": reason})
    if not isinstance(contact_ids, NotGiven):
        body["contact_ids"] = list(contact_ids)
    if not isinstance(expected_holds, NotGiven):
        rows = []
        for row in expected_holds:
            if isinstance(row, CampaignLeadHoldRead):
                contact_id, hold = row.contact_id, row.hold
            else:
                contact_id, hold = row["contact_id"], row["hold"]
            # `hold` must be present: an explicit null means "was not held".
            rows.append(
                {
                    "contact_id": contact_id,
                    "hold": None if hold is None else _hold_body(hold),
                }
            )
        body["expected_holds"] = rows
    return body


def _external_reply_body(
    *,
    source: str,
    note: NotGivenOr[str],
    stop_scope: NotGivenOr[str],
    contact_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
) -> dict[str, Any]:
    body = drop_not_given({"source": source, "note": note, "stop_scope": stop_scope})
    if not isinstance(contact_ids, NotGiven):
        body["contact_ids"] = list(contact_ids)
    return body


def _step_body(
    *,
    name: NotGivenOr[str],
    subject: NotGivenOr[str],
    body_html: NotGivenOr[str],
    body_plain: NotGivenOr[str],
    body_sync: NotGivenOr[bool],
    body_code: NotGivenOr[bool],
    thread_reply: NotGivenOr[bool],
    wait_after: NotGivenOr[int],
    kind: NotGivenOr[str],
    action: NotGivenOr[Mapping[str, Any]],
    conditions: NotGivenOr[Mapping[str, Any]],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "name": name,
            "subject": subject,
            "body_html": body_html,
            "body_plain": body_plain,
            "body_sync": body_sync,
            "body_code": body_code,
            "thread_reply": thread_reply,
            "wait_after": wait_after,
            "kind": kind,
            "action": action,
            "conditions": conditions,
        }
    )


def _variant_body(
    *,
    name: NotGivenOr[str],
    step_id: NotGivenOr[str],
    weight: NotGivenOr[int],
    subject: NotGivenOr[str],
    body_html: NotGivenOr[str],
    body_plain: NotGivenOr[str],
    is_control: NotGivenOr[bool],
    is_active: NotGivenOr[bool],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "name": name,
            "step_id": step_id,
            "weight": weight,
            "subject": subject,
            "body_html": body_html,
            "body_plain": body_plain,
            "is_control": is_control,
            "is_active": is_active,
        }
    )


class Campaigns(SyncAPIResource):
    """Synchronous ``campaigns`` resource."""

    # -- campaign records ----------------------------------------------------
    def create(
        self,
        *,
        name: str,
        kind: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        stop_on_reply: NotGivenOr[bool] = NOT_GIVEN,
        stop_on_meeting: NotGivenOr[bool] = NOT_GIVEN,
        stop_on_company_reply: NotGivenOr[bool] = NOT_GIVEN,
        exclude_contacted: NotGivenOr[bool] = NOT_GIVEN,
        max_per_company: NotGivenOr[int] = NOT_GIVEN,
        priority: NotGivenOr[str] = NOT_GIVEN,
        allocation_mode: NotGivenOr[str] = NOT_GIVEN,
        allocation_weight: NotGivenOr[int] = NOT_GIVEN,
        reserved_slots: NotGivenOr[int] = NOT_GIVEN,
        open_tracking: NotGivenOr[bool] = NOT_GIVEN,
        link_tracking: NotGivenOr[bool] = NOT_GIVEN,
        text_only: NotGivenOr[bool] = NOT_GIVEN,
        daily_limit: NotGivenOr[int] = NOT_GIVEN,
        unsubscribe_header: NotGivenOr[bool] = NOT_GIVEN,
        risky_emails: NotGivenOr[bool] = NOT_GIVEN,
        unsubscribe_mode: NotGivenOr[str] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        start_date: NotGivenOr[str] = NOT_GIVEN,
        end_date: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        timezone_mode: NotGivenOr[str] = NOT_GIVEN,
        days: NotGivenOr[int] = NOT_GIVEN,
        start_time: NotGivenOr[str] = NOT_GIVEN,
        end_time: NotGivenOr[str] = NOT_GIVEN,
        schedule_windows: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        email_tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        folders: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        contact_order_by: NotGivenOr[str] = NOT_GIVEN,
        contact_order_dir: NotGivenOr[str] = NOT_GIVEN,
        contact_order_field: NotGivenOr[str] = NOT_GIVEN,
        sender_strategy: NotGivenOr[str] = NOT_GIVEN,
        rotation_mode: NotGivenOr[str] = NOT_GIVEN,
        follow_up_sender: NotGivenOr[str] = NOT_GIVEN,
        ramp_enabled: NotGivenOr[bool] = NOT_GIVEN,
        ramp_start: NotGivenOr[int] = NOT_GIVEN,
        ramp_increment: NotGivenOr[int] = NOT_GIVEN,
        ramp_ceiling: NotGivenOr[int] = NOT_GIVEN,
        warmup_graduation: NotGivenOr[bool] = NOT_GIVEN,
        esp_match_mode: NotGivenOr[str] = NOT_GIVEN,
        esp_rules: NotGivenOr[Mapping[str, Mapping[str, Any]]] = NOT_GIVEN,
        max_new_leads_per_day: NotGivenOr[int] = NOT_GIVEN,
        prioritize_new_leads: NotGivenOr[bool] = NOT_GIVEN,
        entry_delay_minutes: NotGivenOr[int] = NOT_GIVEN,
        continuous: NotGivenOr[bool] = NOT_GIVEN,
        tracking_domain: NotGivenOr[str] = NOT_GIVEN,
        utm_tracking: NotGivenOr[bool] = NOT_GIVEN,
        utm_source: NotGivenOr[str] = NOT_GIVEN,
        utm_medium: NotGivenOr[str] = NOT_GIVEN,
        utm_campaign: NotGivenOr[str] = NOT_GIVEN,
        guardrail_enabled: NotGivenOr[bool] = NOT_GIVEN,
        guardrail_bounce_rate_max: NotGivenOr[float] = NOT_GIVEN,
        guardrail_complaint_rate_max: NotGivenOr[float] = NOT_GIVEN,
        guardrail_reply_rate_min: NotGivenOr[float] = NOT_GIVEN,
        guardrail_min_sample: NotGivenOr[int] = NOT_GIVEN,
        guardrail_window_days: NotGivenOr[int] = NOT_GIVEN,
        steps: NotGivenOr[Sequence[Mapping[str, Any]]] = NOT_GIVEN,
        variants: NotGivenOr[Sequence[Mapping[str, Any]]] = NOT_GIVEN,
        senders: NotGivenOr[Sequence[Mapping[str, Any]]] = NOT_GIVEN,
        advanced_overrides: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> Campaign:
        """Create a campaign.

        Only *name* is required; every other field falls back to a sane
        default, so a minimal ``create(name=...)`` produces a usable draft.

        Args:
            name: A human-readable name for the campaign.
            kind: Retired. Current servers ignore it (one-time emails were
                removed); it is kept so existing calls keep working.
            description: An optional longer description.
            stop_on_reply: Stop sequencing a contact once they reply.
            stop_on_meeting: Stop sequencing a contact once they book a meeting
                (on by default).
            stop_on_company_reply: Also stop a lead when someone else on its email
                domain writes to a mailbox that emailed the lead (off by default).
                Personal mail domains and automatic replies never count.
            exclude_contacted: Skip contacts another campaign in the workspace
                already reached or reserved (off by default).
            max_per_company: Cap the distinct people reached per company across
                the workspace's campaigns, 0 to 10000; ``0`` is no cap.
            priority: ``high``, ``normal`` or ``low``. Breaks ties and sets the
                automatic weight when campaigns share a mailbox.
            allocation_mode: How shared mailboxes are split: ``smart``,
                ``weighted`` or ``reserved``.
            allocation_weight: 1 to 100 for weighted sharing; ``0`` derives it
                from *priority*.
            reserved_slots: Slots held per mailbox, 0 to 1000, when capacity
                allows.
            open_tracking: Enable open tracking.
            link_tracking: Enable link/click tracking.
            text_only: Send plain text only.
            daily_limit: Max emails per day across the campaign.
            unsubscribe_header: Add a ``List-Unsubscribe`` header.
            risky_emails: Allow sending to addresses flagged as risky.
            unsubscribe_mode: The in-body opt-out appended after the signature:
                ``inherit`` (the workspace default), ``text``, ``link`` or ``off``.
            cc: Addresses to CC on every send.
            bcc: Addresses to BCC on every send.
            start_date: RFC 3339 date the campaign may start sending.
            end_date: RFC 3339 date the campaign stops sending.
            timezone: IANA timezone the schedule is interpreted in.
            timezone_mode: Whose clock the sending windows are read on:
                ``campaign`` (default) or ``recipient`` (each lead's own
                timezone, worked out from their record; a lead nothing places
                uses the campaign's). Check the split first with
                :meth:`lead_timezones`.
            days: Weekday bitmask for the sending window.
            start_time: Daily window start (``"HH:MM"``).
            end_time: Daily window end (``"HH:MM"``).
            schedule_windows: Per-day windows; supersedes
                *days*/*start_time*/*end_time*.
            email_tags: Mailbox tags to draw senders from.
            folders: Folder ids to file the campaign under.
            contact_order_by: Which contact ordering leads are drawn in.
            contact_order_dir: ``asc`` or ``desc``.
            contact_order_field: A custom field to order by.
            sender_strategy: ``tags`` (senders resolved from *email_tags*) or
                ``explicit`` (the campaign's own sender pool).
            rotation_mode: How volume spreads across the chosen mailboxes.
            follow_up_sender: Which mailbox a lead's follow-ups leave from:
                ``same`` (default, the mailbox that sent the first email),
                ``same_domain`` (rotate among mailboxes on that domain) or
                ``rotate`` (place each step through the rotation like a first
                email).
            ramp_enabled: Ramp the campaign's daily volume up over time.
            ramp_start: The first day's ramp ceiling.
            ramp_increment: How much the ramp ceiling rises each day.
            ramp_ceiling: Where the ramp stops rising.
            warmup_graduation: Hold mailboxes whose warmup is running or paused
                to the reply-earned ceiling in this campaign (5 a day plus one
                for each lead who replied in the last seven days). Defaults to
                ``True``; ``False`` leaves the mailbox caps, ``daily_limit`` and
                the ramp in charge.
            esp_match_mode: ESP matching: ``off``, ``prefer`` or ``strict``.
            esp_rules: Rules per recipient provider, over *esp_match_mode*, as
                ``{provider: {"action", "senders", "mailboxes",
                "daily_limit"}}``. A provider is ``google``, ``microsoft``,
                ``other`` or one mail host such as ``yahoo``. ``action`` is
                ``default``, ``any``, ``prefer``, ``only``, ``never`` or
                ``skip``. The object replaces every stored rule; ``{}``
                removes them.
            max_new_leads_per_day: New-lead throttle; ``0`` is unlimited.
            prioritize_new_leads: Accepted for compatibility; due follow-ups
                take precedence.
            entry_delay_minutes: Hold a contact's first email back this many
                minutes after they enter the campaign; ``0`` sends at once.
            continuous: Keep the campaign active when it runs out of leads: it waits,
                idle, for more instead of finishing.
            tracking_domain: A campaign-scoped tracking domain, honored once verified.
            utm_tracking: Append UTM parameters to every link in the body.
            utm_source: The ``utm_source`` value (default ``"warmbly"``).
            utm_medium: The ``utm_medium`` value (default ``"email"``).
            utm_campaign: The ``utm_campaign`` value (default: the campaign name).
            guardrail_enabled: Auto-pause the campaign the moment a rate band is
                breached.
            guardrail_bounce_rate_max: Pause at or above this bounce rate; ``0``
                disables the rule.
            guardrail_complaint_rate_max: Pause at or above this complaint rate; ``0``
                disables the rule.
            guardrail_reply_rate_min: Pause *below* this reply rate; ``0`` disables the
                rule.
            guardrail_min_sample: The smallest sample a guardrail rule will act on.
            guardrail_window_days: The rolling window the rates are measured over.
            steps: Initial sequence steps, in order; they can also be added later with
                :meth:`create_step`. A step may carry its own ``variants``
                (``name``, ``weight``, ``subject``, ``body_html``,
                ``body_plain``, ``is_control``) to split that email.
            variants: Legacy campaign-wide A/B variants. Use a step's own
                ``variants`` to split one email.
            senders: The explicit sender pool, for ``sender_strategy="explicit"``.
            advanced_overrides: Per-campaign overrides of the organization's outreach
                settings.
        """
        return self._post(
            "/campaigns",
            cast_to=Campaign,
            body=_campaign_body(
                for_create=True,
                name=name,
                kind=kind,
                description=description,
                stop_on_reply=stop_on_reply,
                stop_on_meeting=stop_on_meeting,
                stop_on_company_reply=stop_on_company_reply,
                exclude_contacted=exclude_contacted,
                max_per_company=max_per_company,
                priority=priority,
                allocation_mode=allocation_mode,
                allocation_weight=allocation_weight,
                reserved_slots=reserved_slots,
                open_tracking=open_tracking,
                link_tracking=link_tracking,
                text_only=text_only,
                daily_limit=daily_limit,
                unsubscribe_header=unsubscribe_header,
                risky_emails=risky_emails,
                unsubscribe_mode=unsubscribe_mode,
                cc=cc,
                bcc=bcc,
                start_date=start_date,
                end_date=end_date,
                timezone=timezone,
                timezone_mode=timezone_mode,
                days=days,
                start_time=start_time,
                end_time=end_time,
                schedule_windows=schedule_windows,
                email_tags=email_tags,
                folders=folders,
                contact_order_by=contact_order_by,
                contact_order_dir=contact_order_dir,
                contact_order_field=contact_order_field,
                sender_strategy=sender_strategy,
                rotation_mode=rotation_mode,
                follow_up_sender=follow_up_sender,
                ramp_enabled=ramp_enabled,
                ramp_start=ramp_start,
                ramp_increment=ramp_increment,
                ramp_ceiling=ramp_ceiling,
                warmup_graduation=warmup_graduation,
                esp_match_mode=esp_match_mode,
                esp_rules=esp_rules,
                max_new_leads_per_day=max_new_leads_per_day,
                prioritize_new_leads=prioritize_new_leads,
                entry_delay_minutes=entry_delay_minutes,
                continuous=continuous,
                tracking_domain=tracking_domain,
                utm_tracking=utm_tracking,
                utm_source=utm_source,
                utm_medium=utm_medium,
                utm_campaign=utm_campaign,
                guardrail_enabled=guardrail_enabled,
                guardrail_bounce_rate_max=guardrail_bounce_rate_max,
                guardrail_complaint_rate_max=guardrail_complaint_rate_max,
                guardrail_reply_rate_min=guardrail_reply_rate_min,
                guardrail_min_sample=guardrail_min_sample,
                guardrail_window_days=guardrail_window_days,
                steps=steps,
                variants=variants,
                senders=senders,
                advanced_overrides=advanced_overrides,
            ),
            options=options,
        )

    def list(
        self,
        *,
        q: NotGivenOr[str] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        folder: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[Campaign]:
        """List campaigns (auto-paginating).

        Args:
            q: Search string matched against the campaign name.
            status: Restrict to one status.
            folder: Restrict to one folder id.
        """
        return self._get_api_list(
            "/campaigns",
            model=Campaign,
            query={
                "q": q,
                "status": status,
                "folder": folder,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    def overview(self, *, options: RequestOptions | None = None) -> CampaignsOverview:
        """Return status-bucket counts and per-folder totals."""
        return self._get(
            "/campaigns-overview", cast_to=CampaignsOverview, options=options
        )

    def estimate(
        self,
        *,
        segment_ids: Sequence[str] = (),
        email_tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        daily_limit: NotGivenOr[int] = NOT_GIVEN,
        days: NotGivenOr[int] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        start_date: NotGivenOr[str] = NOT_GIVEN,
        start_time: NotGivenOr[str] = NOT_GIVEN,
        end_time: NotGivenOr[str] = NOT_GIVEN,
        step_waits: NotGivenOr[Sequence[int]] = NOT_GIVEN,
        warmup_graduation: NotGivenOr[bool] = NOT_GIVEN,
        ramp_enabled: NotGivenOr[bool] = NOT_GIVEN,
        ramp_start: NotGivenOr[int] = NOT_GIVEN,
        ramp_increment: NotGivenOr[int] = NOT_GIVEN,
        ramp_ceiling: NotGivenOr[int] = NOT_GIVEN,
        priority: NotGivenOr[str] = NOT_GIVEN,
        allocation_mode: NotGivenOr[str] = NOT_GIVEN,
        allocation_weight: NotGivenOr[int] = NOT_GIVEN,
        reserved_slots: NotGivenOr[int] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignEstimate:
        """Project an audience against a sender pool before a campaign exists.

        Answers "how many people is this, and how long will reaching them
        take" without writing anything.

        Args:
            segment_ids: The segments making up the audience. May be empty
                when *campaign_id* names a saved campaign that already has
                leads.
            email_tag_ids: Mailbox tags the senders would be drawn from.
            daily_limit: The per-campaign daily cap to project under.
            days: Weekday bitmask for the sending window.
            timezone: IANA timezone the schedule is interpreted in.
            start_date: RFC 3339 date sending would start.
            start_time: Daily sending window start (``"HH:MM"``); defaults to
                the scheduler's window.
            end_time: Daily sending window end (``"HH:MM"``).
            step_waits: Each follow-up's ``wait_after`` in days, in order, at
                most 30. Empty is a single email.
            warmup_graduation: Project under the warmup graduation ceiling, as
                on create. Defaults to the saved campaign's, else ``True``.
            ramp_enabled: Project a ramp schedule, as on create.
            ramp_start: The ramp's first-day volume, as on create.
            ramp_increment: The ramp's daily increase, as on create.
            ramp_ceiling: The ramp's ceiling, as on create. Unsent ramp fields
                come from the saved campaign, else a new campaign's defaults.
            priority: Priority on shared mailboxes, as on create.
            allocation_mode: How shared mailboxes are split, as on create.
            allocation_weight: The weight for weighted sharing, as on create.
            reserved_slots: Slots held per mailbox, as on create.
            campaign_id: Project a saved campaign, filling anything not sent
                from it.
        """
        return self._post(
            "/campaigns-estimate",
            cast_to=CampaignEstimate,
            body=drop_not_given(
                {
                    "segment_ids": list(segment_ids),
                    "email_tag_ids": email_tag_ids,
                    "daily_limit": daily_limit,
                    "days": days,
                    "timezone": timezone,
                    "start_date": start_date,
                    "start_time": start_time,
                    "end_time": end_time,
                    "step_waits": step_waits,
                    "warmup_graduation": warmup_graduation,
                    "ramp_enabled": ramp_enabled,
                    "ramp_start": ramp_start,
                    "ramp_increment": ramp_increment,
                    "ramp_ceiling": ramp_ceiling,
                    "priority": priority,
                    "allocation_mode": allocation_mode,
                    "allocation_weight": allocation_weight,
                    "reserved_slots": reserved_slots,
                    "campaign_id": campaign_id,
                }
            ),
            options=options,
        )

    def preview_template(
        self,
        *,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        contact: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        step_id: NotGivenOr[str] = NOT_GIVEN,
        saved_copy: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignTemplatePreview:
        """Render subject/body exactly as the send path would. No side effects.

        Args:
            subject: The subject template.
            body_html: The HTML body template.
            body_plain: The plain-text body template.
            contact: Overrides for the sample contact the preview renders
                against (``first_name``, ``last_name``, ``email``, ``company``,
                ``phone``, ``custom_fields``).
            contact_id: A real contact of the organization to render for,
                instead of the built-in sample. Needs ``read_contacts``.
            campaign_id: The campaign whose opt-out footer, plain-text setting
                and attachments apply.
            account_id: The mailbox whose signature applies, and which is
                reported back as the sender.
            step_id: The step being previewed, so the attachment list is the
                one that step actually sends. Omitted lists the campaign-wide
                files only.
            saved_copy: Render the saved step as *contact_id* will receive it,
                with their own edit or A/B arm, instead of the templates
                passed here. Needs *campaign_id*, *step_id* and *contact_id*,
                and no *contact* overrides.
        """
        return self._post(
            "/campaign-template-preview",
            cast_to=CampaignTemplatePreview,
            body=drop_not_given(
                {
                    "subject": subject,
                    "body_html": body_html,
                    "body_plain": body_plain,
                    "contact": contact,
                    "contact_id": contact_id,
                    "campaign_id": campaign_id,
                    "account_id": account_id,
                    "step_id": step_id,
                    "saved_copy": saved_copy,
                }
            ),
            options=options,
        )

    def retrieve(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> Campaign:
        """Retrieve a single campaign by id."""
        return self._get(f"/campaigns/{campaign_id}", cast_to=Campaign, options=options)

    def update(
        self,
        campaign_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        stop_on_reply: NotGivenOr[bool] = NOT_GIVEN,
        stop_on_meeting: NotGivenOr[bool] = NOT_GIVEN,
        stop_on_company_reply: NotGivenOr[bool] = NOT_GIVEN,
        exclude_contacted: NotGivenOr[bool] = NOT_GIVEN,
        max_per_company: NotGivenOr[int] = NOT_GIVEN,
        priority: NotGivenOr[str] = NOT_GIVEN,
        allocation_mode: NotGivenOr[str] = NOT_GIVEN,
        allocation_weight: NotGivenOr[int] = NOT_GIVEN,
        reserved_slots: NotGivenOr[int] = NOT_GIVEN,
        open_tracking: NotGivenOr[bool] = NOT_GIVEN,
        link_tracking: NotGivenOr[bool] = NOT_GIVEN,
        text_only: NotGivenOr[bool] = NOT_GIVEN,
        daily_limit: NotGivenOr[int] = NOT_GIVEN,
        unsubscribe_header: NotGivenOr[bool] = NOT_GIVEN,
        risky_emails: NotGivenOr[bool] = NOT_GIVEN,
        unsubscribe_mode: NotGivenOr[str] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        start_date: NotGivenOr[str] = NOT_GIVEN,
        end_date: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        timezone_mode: NotGivenOr[str] = NOT_GIVEN,
        days: NotGivenOr[int] = NOT_GIVEN,
        start_time: NotGivenOr[str] = NOT_GIVEN,
        end_time: NotGivenOr[str] = NOT_GIVEN,
        schedule_windows: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        email_tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        folders: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        contact_order_by: NotGivenOr[str] = NOT_GIVEN,
        contact_order_dir: NotGivenOr[str] = NOT_GIVEN,
        contact_order_field: NotGivenOr[str] = NOT_GIVEN,
        sender_strategy: NotGivenOr[str] = NOT_GIVEN,
        rotation_mode: NotGivenOr[str] = NOT_GIVEN,
        follow_up_sender: NotGivenOr[str] = NOT_GIVEN,
        ramp_enabled: NotGivenOr[bool] = NOT_GIVEN,
        ramp_start: NotGivenOr[int] = NOT_GIVEN,
        ramp_increment: NotGivenOr[int] = NOT_GIVEN,
        ramp_ceiling: NotGivenOr[int] = NOT_GIVEN,
        warmup_graduation: NotGivenOr[bool] = NOT_GIVEN,
        esp_match_mode: NotGivenOr[str] = NOT_GIVEN,
        esp_rules: NotGivenOr[Mapping[str, Mapping[str, Any]]] = NOT_GIVEN,
        max_new_leads_per_day: NotGivenOr[int] = NOT_GIVEN,
        prioritize_new_leads: NotGivenOr[bool] = NOT_GIVEN,
        entry_delay_minutes: NotGivenOr[int] = NOT_GIVEN,
        continuous: NotGivenOr[bool] = NOT_GIVEN,
        tracking_domain: NotGivenOr[str] = NOT_GIVEN,
        utm_tracking: NotGivenOr[bool] = NOT_GIVEN,
        utm_source: NotGivenOr[str] = NOT_GIVEN,
        utm_medium: NotGivenOr[str] = NOT_GIVEN,
        utm_campaign: NotGivenOr[str] = NOT_GIVEN,
        guardrail_enabled: NotGivenOr[bool] = NOT_GIVEN,
        guardrail_bounce_rate_max: NotGivenOr[float] = NOT_GIVEN,
        guardrail_complaint_rate_max: NotGivenOr[float] = NOT_GIVEN,
        guardrail_reply_rate_min: NotGivenOr[float] = NOT_GIVEN,
        guardrail_min_sample: NotGivenOr[int] = NOT_GIVEN,
        guardrail_window_days: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> Campaign:
        """Update a campaign.

        The explicit sender *list* is edited with :meth:`set_senders`; only the
        strategy and rotation toggles ride this call.

        Args:
            campaign_id: The campaign id.
            name: A new name for the campaign.
            status: The campaign status to move to. Changing it to anything but
                ``paused`` or ``draft`` also needs the ``SEND_CAMPAIGNS``
                permission; prefer :meth:`start` and :meth:`stop`.
            description: An optional longer description.
            stop_on_reply: Stop sequencing a contact once they reply.
            stop_on_meeting: Stop sequencing a contact once they book a meeting
                (on by default).
            stop_on_company_reply: Also stop a lead when someone else on its email
                domain writes to a mailbox that emailed the lead (off by default).
                Personal mail domains and automatic replies never count.
            exclude_contacted: Skip contacts another campaign in the workspace
                already reached or reserved (off by default).
            max_per_company: Cap the distinct people reached per company across
                the workspace's campaigns, 0 to 10000; ``0`` is no cap.
            priority: ``high``, ``normal`` or ``low``. Breaks ties and sets the
                automatic weight when campaigns share a mailbox.
            allocation_mode: How shared mailboxes are split: ``smart``,
                ``weighted`` or ``reserved``.
            allocation_weight: 1 to 100 for weighted sharing; ``0`` derives it
                from *priority*.
            reserved_slots: Slots held per mailbox, 0 to 1000, when capacity
                allows.
            open_tracking: Enable open tracking.
            link_tracking: Enable link/click tracking.
            text_only: Send plain text only.
            daily_limit: Max emails per day across the campaign.
            unsubscribe_header: Add a ``List-Unsubscribe`` header.
            risky_emails: Allow sending to addresses flagged as risky.
            unsubscribe_mode: The in-body opt-out appended after the signature:
                ``inherit`` (the workspace default), ``text``, ``link`` or ``off``.
            cc: Addresses to CC on every send.
            bcc: Addresses to BCC on every send.
            start_date: RFC 3339 date the campaign may start sending.
            end_date: RFC 3339 date the campaign stops sending.
            timezone: IANA timezone the schedule is interpreted in.
            timezone_mode: Whose clock the sending windows are read on:
                ``campaign`` (default) or ``recipient`` (each lead's own
                timezone, worked out from their record; a lead nothing places
                uses the campaign's). Check the split first with
                :meth:`lead_timezones`.
            days: Weekday bitmask for the sending window.
            start_time: Daily window start (``"HH:MM"``).
            end_time: Daily window end (``"HH:MM"``).
            schedule_windows: Per-day windows; supersedes
                *days*/*start_time*/*end_time*.
            email_tags: Mailbox tags to draw senders from.
            folders: Folder ids to file the campaign under.
            contact_order_by: Which contact ordering leads are drawn in.
            contact_order_dir: ``asc`` or ``desc``.
            contact_order_field: A custom field to order by.
            sender_strategy: ``tags`` (senders resolved from *email_tags*) or
                ``explicit`` (the campaign's own sender pool).
            rotation_mode: How volume spreads across the chosen mailboxes.
            follow_up_sender: Which mailbox a lead's follow-ups leave from:
                ``same`` (default, the mailbox that sent the first email),
                ``same_domain`` (rotate among mailboxes on that domain) or
                ``rotate`` (place each step through the rotation like a first
                email).
            ramp_enabled: Ramp the campaign's daily volume up over time.
            ramp_start: The first day's ramp ceiling.
            ramp_increment: How much the ramp ceiling rises each day.
            ramp_ceiling: Where the ramp stops rising.
            warmup_graduation: Hold mailboxes whose warmup is running or paused
                to the reply-earned ceiling in this campaign (5 a day plus one
                for each lead who replied in the last seven days). Defaults to
                ``True``; ``False`` leaves the mailbox caps, ``daily_limit`` and
                the ramp in charge.
            esp_match_mode: ESP matching: ``off``, ``prefer`` or ``strict``.
            esp_rules: Rules per recipient provider, over *esp_match_mode*, as
                ``{provider: {"action", "senders", "mailboxes",
                "daily_limit"}}``. A provider is ``google``, ``microsoft``,
                ``other`` or one mail host such as ``yahoo``. ``action`` is
                ``default``, ``any``, ``prefer``, ``only``, ``never`` or
                ``skip``. The object replaces every stored rule; ``{}``
                removes them.
            max_new_leads_per_day: New-lead throttle; ``0`` is unlimited.
            prioritize_new_leads: Accepted for compatibility; due follow-ups
                take precedence.
            entry_delay_minutes: Hold a contact's first email back this many
                minutes after they enter the campaign; ``0`` sends at once.
            continuous: Keep the campaign active when it runs out of leads: it waits,
                idle, for more instead of finishing.
            tracking_domain: A campaign-scoped tracking domain, honored once verified.
            utm_tracking: Append UTM parameters to every link in the body.
            utm_source: The ``utm_source`` value (default ``"warmbly"``).
            utm_medium: The ``utm_medium`` value (default ``"email"``).
            utm_campaign: The ``utm_campaign`` value (default: the campaign name).
            guardrail_enabled: Auto-pause the campaign the moment a rate band is
                breached.
            guardrail_bounce_rate_max: Pause at or above this bounce rate; ``0``
                disables the rule.
            guardrail_complaint_rate_max: Pause at or above this complaint rate; ``0``
                disables the rule.
            guardrail_reply_rate_min: Pause *below* this reply rate; ``0`` disables the
                rule.
            guardrail_min_sample: The smallest sample a guardrail rule will act on.
            guardrail_window_days: The rolling window the rates are measured over.
        """
        return self._patch(
            f"/campaigns/{campaign_id}",
            cast_to=Campaign,
            body=_campaign_body(
                name=name,
                status=status,
                description=description,
                stop_on_reply=stop_on_reply,
                stop_on_meeting=stop_on_meeting,
                stop_on_company_reply=stop_on_company_reply,
                exclude_contacted=exclude_contacted,
                max_per_company=max_per_company,
                priority=priority,
                allocation_mode=allocation_mode,
                allocation_weight=allocation_weight,
                reserved_slots=reserved_slots,
                open_tracking=open_tracking,
                link_tracking=link_tracking,
                text_only=text_only,
                daily_limit=daily_limit,
                unsubscribe_header=unsubscribe_header,
                risky_emails=risky_emails,
                unsubscribe_mode=unsubscribe_mode,
                cc=cc,
                bcc=bcc,
                start_date=start_date,
                end_date=end_date,
                timezone=timezone,
                timezone_mode=timezone_mode,
                days=days,
                start_time=start_time,
                end_time=end_time,
                schedule_windows=schedule_windows,
                email_tags=email_tags,
                folders=folders,
                contact_order_by=contact_order_by,
                contact_order_dir=contact_order_dir,
                contact_order_field=contact_order_field,
                sender_strategy=sender_strategy,
                rotation_mode=rotation_mode,
                follow_up_sender=follow_up_sender,
                ramp_enabled=ramp_enabled,
                ramp_start=ramp_start,
                ramp_increment=ramp_increment,
                ramp_ceiling=ramp_ceiling,
                warmup_graduation=warmup_graduation,
                esp_match_mode=esp_match_mode,
                esp_rules=esp_rules,
                max_new_leads_per_day=max_new_leads_per_day,
                prioritize_new_leads=prioritize_new_leads,
                entry_delay_minutes=entry_delay_minutes,
                continuous=continuous,
                tracking_domain=tracking_domain,
                utm_tracking=utm_tracking,
                utm_source=utm_source,
                utm_medium=utm_medium,
                utm_campaign=utm_campaign,
                guardrail_enabled=guardrail_enabled,
                guardrail_bounce_rate_max=guardrail_bounce_rate_max,
                guardrail_complaint_rate_max=guardrail_complaint_rate_max,
                guardrail_reply_rate_min=guardrail_reply_rate_min,
                guardrail_min_sample=guardrail_min_sample,
                guardrail_window_days=guardrail_window_days,
            ),
            options=options,
        )

    def delete(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignDeleted:
        """Delete a campaign."""
        return self._delete(
            f"/campaigns/{campaign_id}", cast_to=CampaignDeleted, options=options
        )

    def duplicate(
        self,
        campaign_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> Campaign:
        """Create a draft copy of a campaign's configuration.

        The copy carries the settings and the sequence, not the leads or the
        sending history.

        Args:
            campaign_id: The campaign to copy.
            name: A name for the copy. Omitted, the server derives one.
        """
        return self._post(
            f"/campaigns/{campaign_id}/duplicate",
            cast_to=Campaign,
            body=drop_not_given({"name": name}),
            options=options,
        )

    def copy_to(
        self,
        campaign_id: str,
        *,
        organization_ids: Sequence[str],
        template_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> WorkspaceCopyResponse:
        """Copy a campaign into other workspaces you belong to, as drafts.

        The copy carries the configuration and sequence, not the leads or the
        sending history. Each destination is copied on its own: one refused
        or failed workspace does not stop the others, and its entry in the
        response says why. A destination is written only where you are an
        accepted, unrestricted member allowed to manage campaigns.

        Requires the ``READ_CAMPAIGNS`` permission on the source campaign.
        With an API key or OAuth token the key also needs
        ``WRITE_CAMPAIGNS`` (plus ``READ_TEMPLATES`` and ``WRITE_TEMPLATES``
        when ``template_ids`` is sent), and it reaches only its own
        workspace: ``organization_ids`` may then name only that workspace
        (the server answers ``403`` with
        ``cross_workspace_copy_requires_session`` otherwise). Copying across
        workspaces needs a signed-in dashboard session.

        Args:
            campaign_id: The campaign to copy.
            organization_ids: The destination workspaces, 1 to 10.
            template_ids: Reply templates of the source workspace to copy
                along with the campaign, up to 50.
        """
        return self._post(
            f"/campaigns/{campaign_id}/copy-to",
            cast_to=WorkspaceCopyResponse,
            body=drop_not_given(
                {
                    "organization_ids": list(organization_ids),
                    "template_ids": (
                        NOT_GIVEN
                        if isinstance(template_ids, NotGiven)
                        else list(template_ids)
                    ),
                }
            ),
            options=options,
        )

    def lead_timezones(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignLeadTimezones:
        """Count a campaign's leads by the timezone their records resolve to.

        Use it to check the schedule against where the leads are before
        launch. Requires the ``READ_CAMPAIGNS`` permission.

        Args:
            campaign_id: The campaign to inspect.
        """
        return self._get(
            f"/campaigns/{campaign_id}/lead-timezones",
            cast_to=CampaignLeadTimezones,
            options=options,
        )

    # -- advanced settings ---------------------------------------------------
    def retrieve_advanced(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignAdvanced:
        """Retrieve a campaign's overrides of the org's outreach settings."""
        return self._get(
            f"/campaigns/{campaign_id}/advanced",
            cast_to=CampaignAdvanced,
            options=options,
        )

    def update_advanced(
        self,
        campaign_id: str,
        *,
        settings: Mapping[str, Any],
        options: RequestOptions | None = None,
    ) -> None:
        """Replace a campaign's outreach-settings overrides.

        Args:
            campaign_id: The campaign to configure.
            settings: The overrides tree, shaped like the organization
                settings returned by ``client.outreach.settings()``.
        """
        return self._patch(
            f"/campaigns/{campaign_id}/advanced",
            cast_to=type(None),
            body={"settings": dict(settings)},
            options=options,
        )

    # -- sequence steps ------------------------------------------------------
    def list_steps(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[CampaignStep]:
        """List a campaign's sequence steps, in order."""
        return self._get_api_list(
            f"/campaigns/{campaign_id}/steps", model=CampaignStep, options=options
        )

    def create_step(
        self,
        campaign_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        body_sync: NotGivenOr[bool] = NOT_GIVEN,
        body_code: NotGivenOr[bool] = NOT_GIVEN,
        thread_reply: NotGivenOr[bool] = NOT_GIVEN,
        wait_after: NotGivenOr[int] = NOT_GIVEN,
        kind: NotGivenOr[str] = NOT_GIVEN,
        action: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        conditions: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignStep:
        """Add a step to a campaign's sequence, detached from the others.

        Takes the same fields as :meth:`update_step`, applied to the new step,
        so a step can be created with its copy in one call; with none, the
        step is created blank. A body the update refuses creates nothing. Use
        :meth:`append_step` to connect the new step to the end of a linear
        sequence. Requires the ``WRITE_CAMPAIGNS`` permission.
        """
        body = _step_body(
            name=name,
            subject=subject,
            body_html=body_html,
            body_plain=body_plain,
            body_sync=body_sync,
            body_code=body_code,
            thread_reply=thread_reply,
            wait_after=wait_after,
            kind=kind,
            action=action,
            conditions=conditions,
        )
        return self._post(
            f"/campaigns/{campaign_id}/steps",
            cast_to=CampaignStep,
            body=body or None,
            options=options,
        )

    def append_step(
        self,
        campaign_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        body_sync: NotGivenOr[bool] = NOT_GIVEN,
        body_code: NotGivenOr[bool] = NOT_GIVEN,
        thread_reply: NotGivenOr[bool] = NOT_GIVEN,
        wait_after: NotGivenOr[int] = NOT_GIVEN,
        kind: NotGivenOr[str] = NOT_GIVEN,
        action: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        conditions: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignStep:
        """Add a step to the end of a linear sequence and connect it.

        Creating the step and connecting the previous one happen together.
        The first step needs no predecessor. An active campaign, an explicit
        stop, a branch or disconnected steps answer ``409`` without creating
        anything: pause an active campaign first, and for a branching
        sequence use :meth:`create_step`. Takes the same fields as
        :meth:`update_step`. Requires the ``WRITE_CAMPAIGNS`` permission.
        """
        body = _step_body(
            name=name,
            subject=subject,
            body_html=body_html,
            body_plain=body_plain,
            body_sync=body_sync,
            body_code=body_code,
            thread_reply=thread_reply,
            wait_after=wait_after,
            kind=kind,
            action=action,
            conditions=conditions,
        )
        return self._post(
            f"/campaigns/{campaign_id}/steps/append",
            cast_to=CampaignStep,
            body=body or None,
            options=options,
        )

    def reorder_steps(
        self,
        campaign_id: str,
        *,
        step_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignStep:
        """Put the steps of a linear sequence in a new order.

        Each position keeps its wait, so the order changes which step is sent
        at each point, not when. Only while the campaign is not running and
        has not sent a step yet. Name every step once; the same request
        again gives the same result. Answers the step now first. Requires the
        ``WRITE_CAMPAIGNS`` permission.

        Args:
            campaign_id: The campaign.
            step_ids: Every step of the campaign, in the new order.
        """
        return self._patch(
            f"/campaigns/{campaign_id}/steps/reorder",
            cast_to=CampaignStep,
            body={"step_ids": list(step_ids)},
            options=options,
        )

    def update_step(
        self,
        campaign_id: str,
        step_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        body_sync: NotGivenOr[bool] = NOT_GIVEN,
        body_code: NotGivenOr[bool] = NOT_GIVEN,
        thread_reply: NotGivenOr[bool] = NOT_GIVEN,
        wait_after: NotGivenOr[int] = NOT_GIVEN,
        kind: NotGivenOr[str] = NOT_GIVEN,
        action: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        conditions: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignStep:
        """Update a sequence step.

        Args:
            thread_reply: Send the step as a reply in the contact's existing
                conversation (the default for a step written as a follow-up).
            wait_after: Days to wait before the next step fires.
            kind: The step kind; non-email kinds carry their behaviour in
                *action*.
            action: The action configuration for a non-email step.
            conditions: Branch conditions gating the step.
        """
        return self._patch(
            f"/campaigns/{campaign_id}/steps/{step_id}",
            cast_to=CampaignStep,
            body=_step_body(
                name=name,
                subject=subject,
                body_html=body_html,
                body_plain=body_plain,
                body_sync=body_sync,
                body_code=body_code,
                thread_reply=thread_reply,
                wait_after=wait_after,
                kind=kind,
                action=action,
                conditions=conditions,
            ),
            options=options,
        )

    def delete_step(
        self,
        campaign_id: str,
        step_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> CampaignStepDeleted:
        """Delete a sequence step."""
        return self._delete(
            f"/campaigns/{campaign_id}/steps/{step_id}",
            cast_to=CampaignStepDeleted,
            options=options,
        )

    def set_step_layout(
        self,
        campaign_id: str,
        *,
        positions: Sequence[Mapping[str, Any]],
        options: RequestOptions | None = None,
    ) -> LayoutSaved:
        """Persist the sequence builder's node positions.

        Cosmetic and unaudited.

        Args:
            positions: One ``{"id", "x", "y"}`` entry per step.
        """
        return self._patch(
            f"/campaigns/{campaign_id}/step-layout",
            cast_to=LayoutSaved,
            body={"positions": [dict(p) for p in positions]},
            options=options,
        )

    # -- A/B variants --------------------------------------------------------
    def list_ab_variants(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[CampaignABVariant]:
        """List a campaign's A/B variants."""
        return self._get_api_list(
            f"/campaigns/{campaign_id}/ab-variants",
            model=CampaignABVariant,
            options=options,
        )

    def create_ab_variant(
        self,
        campaign_id: str,
        *,
        name: str,
        step_id: NotGivenOr[str] = NOT_GIVEN,
        weight: NotGivenOr[int] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        is_control: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignABVariant:
        """Create an A/B variant.

        Args:
            name: A label for the variant.
            step_id: Scope the variant to one sequence step.
            weight: The variant's share of the split.
            is_control: Mark this variant as the control.
        """
        return self._post(
            f"/campaigns/{campaign_id}/ab-variants",
            cast_to=CampaignABVariant,
            body=_variant_body(
                name=name,
                step_id=step_id,
                weight=weight,
                subject=subject,
                body_html=body_html,
                body_plain=body_plain,
                is_control=is_control,
                is_active=NOT_GIVEN,
            ),
            options=options,
        )

    def update_ab_variant(
        self,
        campaign_id: str,
        variant_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        weight: NotGivenOr[int] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        is_control: NotGivenOr[bool] = NOT_GIVEN,
        is_active: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignABVariant:
        """Update an A/B variant."""
        return self._patch(
            f"/campaigns/{campaign_id}/ab-variants/{variant_id}",
            cast_to=CampaignABVariant,
            body=_variant_body(
                name=name,
                step_id=NOT_GIVEN,
                weight=weight,
                subject=subject,
                body_html=body_html,
                body_plain=body_plain,
                is_control=is_control,
                is_active=is_active,
            ),
            options=options,
        )

    def delete_ab_variant(
        self,
        campaign_id: str,
        variant_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> CampaignABVariantDeleted:
        """Delete an A/B variant."""
        return self._delete(
            f"/campaigns/{campaign_id}/ab-variants/{variant_id}",
            cast_to=CampaignABVariantDeleted,
            options=options,
        )

    def ab_analysis(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignABAnalysis:
        """Retrieve the A/B performance analysis for a campaign."""
        return self._get(
            f"/campaigns/{campaign_id}/ab-analysis",
            cast_to=CampaignABAnalysis,
            options=options,
        )

    # -- attachments ---------------------------------------------------------
    def list_attachments(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[CampaignAttachment]:
        """List a campaign's attachments, with fresh presigned URLs."""
        return self._get_api_list(
            f"/campaigns/{campaign_id}/attachments",
            model=CampaignAttachment,
            options=options,
        )

    def upload_attachment(
        self,
        campaign_id: str,
        *,
        file: bytes,
        filename: str,
        content_type: str = "application/octet-stream",
        step_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignAttachment:
        """Upload a file attachment (multipart, max 15 MB).

        Args:
            campaign_id: The campaign to attach to.
            file: The raw file bytes.
            filename: The filename recipients see.
            content_type: The file's MIME type.
            step_id: Scope the attachment to one sequence step instead of the
                whole campaign.
        """
        form = drop_not_given({"step_id": step_id})
        return self._client.request(
            cast_to=CampaignAttachment,
            method="POST",
            path=f"/campaigns/{campaign_id}/attachments",
            form=form or None,
            files={"file": (filename, file, content_type)},
            options=options,
        )

    def delete_attachment(
        self,
        campaign_id: str,
        attachment_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> CampaignAttachmentDeleted:
        """Delete an attachment."""
        return self._delete(
            f"/campaigns/{campaign_id}/attachments/{attachment_id}",
            cast_to=CampaignAttachmentDeleted,
            options=options,
        )

    # -- senders + tracking domain ------------------------------------------
    def senders(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignSenders:
        """Retrieve a campaign's explicit sender pool."""
        return self._get(
            f"/campaigns/{campaign_id}/senders",
            cast_to=CampaignSenders,
            options=options,
        )

    def set_senders(
        self,
        campaign_id: str,
        *,
        senders: Sequence[Mapping[str, Any]],
        options: RequestOptions | None = None,
    ) -> CampaignSenders:
        """Replace a campaign's sender pool wholesale.

        Args:
            senders: One ``{"email_account_id", "weight", "enabled"}`` entry
                per mailbox. This is the desired final set, so a ``PUT`` retry
                is safe.
        """
        return self._put(
            f"/campaigns/{campaign_id}/senders",
            cast_to=CampaignSenders,
            body={"senders": [dict(s) for s in senders]},
            options=options,
        )

    # -- linked segments + forms --------------------------------------------
    def list_segments(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignSegments:
        """List the segments linked to a campaign, with live counts."""
        return self._get(
            f"/campaigns/{campaign_id}/segments",
            cast_to=CampaignSegments,
            options=options,
        )

    def set_segments(
        self,
        campaign_id: str,
        *,
        segment_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        initial_segment_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignSegments:
        """Replace a campaign's linked segments.

        A linked segment is a live audience source: its members are enrolled as
        leads immediately and kept current as the segment changes. This is the
        desired final set, so a retry is safe; pass ``[]`` to detach every
        segment.

        Args:
            campaign_id: The campaign id.
            segment_ids: The segments to link, at most 20.
            initial_segment_ids: Sent instead of *segment_ids*. Links these
                only while the campaign is still a draft with no linked
                segments, and otherwise answers ``409``
                ``campaign_segments_not_initial`` and changes nothing.
        """
        return self._put(
            f"/campaigns/{campaign_id}/segments",
            cast_to=CampaignSegments,
            body=drop_not_given(
                {"segment_ids": segment_ids, "initial_segment_ids": initial_segment_ids}
            ),
            options=options,
        )

    def social_accounts(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignSocialAccounts:
        """List the social accounts that run a campaign's social steps.

        Requires the ``READ_CAMPAIGNS`` API permission.
        """
        return self._get(
            f"/campaigns/{campaign_id}/social-accounts",
            cast_to=CampaignSocialAccounts,
            options=options,
        )

    def set_social_accounts(
        self,
        campaign_id: str,
        *,
        account_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignSocialAccounts:
        """Replace the social accounts that run a campaign's social steps.

        This is the desired final set, so a retry is safe; pass ``[]`` to
        remove every social account. A campaign with social steps on a channel
        none of these accounts is on cannot start (``social_accounts_required``).

        Requires the ``WRITE_CAMPAIGNS`` and ``MANAGE_SOCIAL`` API permissions.

        Args:
            campaign_id: The campaign id.
            account_ids: Social account ids from ``client.social.list_accounts``.
        """
        return self._put(
            f"/campaigns/{campaign_id}/social-accounts",
            cast_to=CampaignSocialAccounts,
            body={"account_ids": list(account_ids)},
            options=options,
        )

    def list_forms(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignForms:
        """Report how the forms linked from a campaign performed for it."""
        return self._get(
            f"/campaigns/{campaign_id}/forms",
            cast_to=CampaignForms,
            options=options,
        )

    def verify_tracking_domain(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignTrackingDomainStatus:
        """Re-check the DNS for a campaign's custom tracking domain."""
        return self._post(
            f"/campaigns/{campaign_id}/tracking-domain/verify",
            cast_to=CampaignTrackingDomainStatus,
            options=options,
        )

    # -- run lifecycle -------------------------------------------------------
    def preflight(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignPreflight:
        """Run the pre-launch readiness checks without sending anything."""
        return self._post(
            f"/campaigns/{campaign_id}/preflight",
            cast_to=CampaignPreflight,
            options=options,
        )

    def send_test_email(
        self,
        campaign_id: str,
        *,
        account_id: str,
        recipient: str,
        step_id: NotGivenOr[str] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        expected_attachment_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignTestEmail:
        """Send one real preview email for a campaign step.

        Args:
            campaign_id: The campaign to preview.
            account_id: The mailbox to send from.
            recipient: Where to send the preview.
            step_id: Which step to render; defaults to the first.
            contact_id: Render for this contact instead of a sample. Needs the
                ``READ_CONTACTS`` permission as well.
            expected_attachment_ids: The attachments you reviewed for the step
                (``[]`` for none). The test is refused with ``409``
                ``test_attachments_changed`` unless the step sends exactly
                these. An older server ignores it.
        """
        return self._post(
            f"/campaigns/{campaign_id}/test-email",
            cast_to=CampaignTestEmail,
            body=drop_not_given(
                {
                    "account_id": account_id,
                    "recipient": recipient,
                    "step_id": step_id,
                    "contact_id": contact_id,
                    "expected_attachment_ids": expected_attachment_ids,
                }
            ),
            options=options,
        )

    def start(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignRunState:
        """Start sending. This dispatches real mail."""
        return self._post(
            f"/campaigns/{campaign_id}/start",
            cast_to=CampaignRunState,
            options=options,
        )

    def stop(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignRunState:
        """Stop sending.

        Requires the ``SEND_CAMPAIGNS`` or the ``WRITE_CAMPAIGNS`` permission.
        """
        return self._post(
            f"/campaigns/{campaign_id}/stop",
            cast_to=CampaignRunState,
            options=options,
        )

    def bulk_start(
        self,
        *,
        campaign_ids: Sequence[str],
        acknowledge_list_risk: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Start up to 100 campaigns. This dispatches real mail.

        Each campaign goes through the single :meth:`start` path, and one
        failing does not stop the others: read ``failed`` and the per-row
        ``code``. Requires the ``SEND_CAMPAIGNS`` and ``BULK_CAMPAIGNS``
        permissions.

        Args:
            campaign_ids: The campaigns, 1 to 100.
            acknowledge_list_risk: Applied to every campaign, as on a single
                start.
        """
        return self._post(
            "/campaigns/bulk/start",
            cast_to=BulkMailboxResponse,
            body=drop_not_given(
                {
                    "campaign_ids": list(campaign_ids),
                    "acknowledge_list_risk": acknowledge_list_risk,
                }
            ),
            options=options,
        )

    def bulk_stop(
        self,
        *,
        campaign_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Stop up to 100 campaigns, with a result per campaign.

        Stopping sets a state, so a retry converges. Requires the
        ``BULK_CAMPAIGNS`` permission with ``SEND_CAMPAIGNS`` or
        ``WRITE_CAMPAIGNS``.
        """
        return self._post(
            "/campaigns/bulk/stop",
            cast_to=BulkMailboxResponse,
            body={"campaign_ids": list(campaign_ids)},
            options=options,
        )

    def bulk_delete(
        self,
        *,
        campaign_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Delete up to 100 campaigns, with a result per campaign.

        A retry without the same idempotency key answers ``not_found`` for
        campaigns the first attempt removed. Requires the
        ``WRITE_CAMPAIGNS`` and ``BULK_CAMPAIGNS`` permissions.
        """
        return self._post(
            "/campaigns/bulk/delete",
            cast_to=BulkMailboxResponse,
            body={"campaign_ids": list(campaign_ids)},
            options=options,
        )

    def logs(
        self,
        campaign_id: str,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[CampaignLog]:
        """List a campaign's activity log (auto-paginating).

        Args:
            limit: Page size (1-100; the server defaults to 50).
        """
        return self._get_api_list(
            f"/campaigns/{campaign_id}/logs",
            model=CampaignLog,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    def lead_cc(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> CampaignLeadCCList:
        """List the contacts copied on every email to one lead.

        Requires the ``read_campaigns`` and ``read_contacts`` scopes.
        """
        return self._get(
            f"/campaigns/{campaign_id}/leads/{contact_id}/cc",
            cast_to=CampaignLeadCCList,
            options=options,
        )

    def set_lead_cc(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        contact_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignLeadCCList:
        """Replace the contacts copied on one lead.

        The body is the whole list, so a retry lands on the same state. An
        empty list removes them all. Requires the ``write_campaigns`` and
        ``read_contacts`` scopes.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            contact_ids: The contacts to copy on every email to the lead.
        """
        return self._put(
            f"/campaigns/{campaign_id}/leads/{contact_id}/cc",
            cast_to=CampaignLeadCCList,
            body={"contact_ids": list(contact_ids)},
            options=options,
        )

    def lead_cc_suggestions(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[CampaignLeadCCSuggestion]:
        """Offer the lead's likely colleagues to copy.

        Requires the ``read_campaigns`` and ``read_contacts`` scopes. The list
        is not paginated; it is returned as a single page.
        """
        return self._get_api_list(
            f"/campaigns/{campaign_id}/leads/{contact_id}/cc/suggestions",
            model=CampaignLeadCCSuggestion,
            options=options,
        )

    def lead_hold(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        effective: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignLeadHold:
        """Read whether one lead's flow is currently held.

        Requires the ``read_campaigns`` scope.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            effective: ``True`` answers the hold routing enforces: a send
                waiting for its outcome first (``send_recovery``), then
                review, then the ordinary hold.
        """
        return self._get(
            f"/campaigns/{campaign_id}/leads/{contact_id}/hold",
            cast_to=CampaignLeadHold,
            query={"effective": effective},
            options=options,
        )

    def pause_lead(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        until: NotGivenOr[str] = NOT_GIVEN,
        reason: NotGivenOr[str] = NOT_GIVEN,
        only_if_unheld: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignLeadHold:
        """Park one contact's flow inside one campaign.

        The contact stays subscribed and stays a lead of the campaign; this is
        not an unsubscribe or a suppression. The request states an absolute
        hold, so a retry lands on the same row. Requires the
        ``write_campaigns`` scope.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            until: RFC 3339 time the hold lifts. Omit it to hold with no end,
                which only :meth:`resume_lead` lifts.
            reason: A note on why the lead is held.
            only_if_unheld: Refuse with ``409`` ``lead_already_held`` instead of
                replacing a hold the lead already has. An older server ignores
                it and replaces the hold.
        """
        body = drop_not_given(
            {"until": until, "reason": reason, "only_if_unheld": only_if_unheld}
        )
        return self._post(
            f"/campaigns/{campaign_id}/leads/{contact_id}/pause",
            cast_to=CampaignLeadHold,
            body=body or None,
            options=options,
        )

    def resume_lead(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        expected_hold: NotGivenOr[LeadHold | Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignLeadHold:
        """Lift a lead's hold now.

        Resuming a lead that is not held succeeds. Requires the
        ``write_campaigns`` scope.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            expected_hold: The hold you reviewed, as :meth:`lead_hold` answered
                it. Only that exact hold is lifted; a different one answers
                ``409`` ``lead_hold_changed``, and a lead waiting for review
                or for a send to be confirmed ``lead_hold_not_resumable``. An
                older server ignores it and lifts any ordinary hold.
        """
        body = (
            None
            if isinstance(expected_hold, NotGiven)
            else {"expected_hold": _hold_body(expected_hold)}
        )
        return self._post(
            f"/campaigns/{campaign_id}/leads/{contact_id}/resume",
            cast_to=CampaignLeadHold,
            body=body,
            options=options,
        )

    def bulk_pause_leads(
        self,
        campaign_id: str,
        *,
        contact_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        expected_holds: NotGivenOr[
            Sequence[CampaignLeadHoldRead | Mapping[str, Any]]
        ] = NOT_GIVEN,
        until: NotGivenOr[str | None] = NOT_GIVEN,
        reason: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Hold up to 500 leads of one campaign, with a result per lead.

        Each lead goes through :meth:`pause_lead`; a contact that is not a
        lead of the campaign answers ``not_found`` in its row. The hold is
        absolute, so a retry lands on the same rows. Requires the
        ``WRITE_CAMPAIGNS`` and ``BULK_CAMPAIGNS`` permissions.

        Args:
            campaign_id: The campaign.
            contact_ids: The leads, 1 to 500. Leave it out when sending
                *expected_holds*, which names the leads itself.
            expected_holds: The holds you reviewed: the ``results`` of
                :meth:`bulk_lead_holds`, or ``{"contact_id", "hold"}`` rows
                with ``None`` for a lead that had none. Each lead is written
                only while its hold is still that one; otherwise its row
                answers ``lead_already_held``, ``lead_hold_changed`` or
                ``lead_hold_not_resumable``. Send it without *contact_ids*, so
                a server that predates it refuses the call instead of writing
                unguarded.
            until: RFC 3339 time the holds lift, or ``None`` for no end.
            reason: A note shown next to each hold.
        """
        return self._post(
            f"/campaigns/{campaign_id}/leads/bulk/pause",
            cast_to=BulkMailboxResponse,
            body=_bulk_hold_body(
                contact_ids=contact_ids,
                expected_holds=expected_holds,
                until=until,
                reason=reason,
            ),
            options=options,
        )

    def bulk_resume_leads(
        self,
        campaign_id: str,
        *,
        contact_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        expected_holds: NotGivenOr[
            Sequence[CampaignLeadHoldRead | Mapping[str, Any]]
        ] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Lift the hold on up to 500 leads of one campaign.

        Requires the ``WRITE_CAMPAIGNS`` and ``BULK_CAMPAIGNS`` permissions.

        Args:
            campaign_id: The campaign.
            contact_ids: The leads, 1 to 500. Leave it out when sending
                *expected_holds*, which names the leads itself.
            expected_holds: The holds you reviewed: the ``results`` of
                :meth:`bulk_lead_holds`, or ``{"contact_id", "hold"}`` rows
                with ``None`` for a lead that had none. Each lead is written
                only while its hold is still that one; otherwise its row
                answers ``lead_already_held``, ``lead_hold_changed`` or
                ``lead_hold_not_resumable``. Send it without *contact_ids*, so
                a server that predates it refuses the call instead of writing
                unguarded.
        """
        return self._post(
            f"/campaigns/{campaign_id}/leads/bulk/resume",
            cast_to=BulkMailboxResponse,
            body=_bulk_hold_body(
                contact_ids=contact_ids, expected_holds=expected_holds
            ),
            options=options,
        )

    def bulk_lead_holds(
        self,
        campaign_id: str,
        *,
        contact_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignLeadHolds:
        """Read the effective hold of up to 500 leads at once. Writes nothing.

        Pass the ``results`` to :meth:`bulk_pause_leads` or
        :meth:`bulk_resume_leads` as *expected_holds* to change only leads
        whose hold is still the one you read. Requires the
        ``READ_CAMPAIGNS`` permission.

        Args:
            campaign_id: The campaign.
            contact_ids: The contacts, 1 to 500. Repeats are read once.
        """
        return self._post(
            f"/campaigns/{campaign_id}/leads/bulk/holds",
            cast_to=CampaignLeadHolds,
            body={"contact_ids": list(contact_ids)},
            options=options,
        )

    def record_external_reply(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        source: str,
        note: NotGivenOr[str] = NOT_GIVEN,
        stop_scope: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ExternalRepliesChanged:
        """Record that a lead replied somewhere Warmbly cannot see.

        A lead has at most one current external reply per campaign, so
        repeating the call changes nothing (``changed`` is ``0``). Requires
        the ``WRITE_CAMPAIGNS`` permission.

        Args:
            campaign_id: The campaign that gets the credit.
            contact_id: The lead.
            source: Where they replied: ``email``, ``phone``, ``sms``,
                ``linkedin``, ``whatsapp``, ``in_person`` or ``other``.
            note: A note for the contact's timeline, up to 500 characters.
            stop_scope: ``campaign`` (the default) pauses the lead here,
                ``all_active`` also in every other active campaign, and
                ``none`` leaves sending alone.
        """
        return self._post(
            f"/campaigns/{campaign_id}/leads/{contact_id}/external-reply",
            cast_to=ExternalRepliesChanged,
            body=_external_reply_body(source=source, note=note, stop_scope=stop_scope),
            options=options,
        )

    def bulk_record_external_replies(
        self,
        campaign_id: str,
        *,
        contact_ids: Sequence[str],
        source: str,
        note: NotGivenOr[str] = NOT_GIVEN,
        stop_scope: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ExternalRepliesChanged:
        """Record an external reply for up to 500 leads of one campaign.

        Leads already marked are skipped, and one contact that is not a lead
        of the campaign fails the whole request. Requires the
        ``WRITE_CAMPAIGNS`` and ``BULK_CAMPAIGNS`` permissions.

        Args:
            campaign_id: The campaign that gets the credit.
            contact_ids: The leads, 1 to 500.
            source: As on :meth:`record_external_reply`.
            note: As on :meth:`record_external_reply`.
            stop_scope: As on :meth:`record_external_reply`.
        """
        return self._post(
            f"/campaigns/{campaign_id}/leads/bulk/external-reply",
            cast_to=ExternalRepliesChanged,
            body=_external_reply_body(
                source=source,
                note=note,
                stop_scope=stop_scope,
                contact_ids=contact_ids,
            ),
            options=options,
        )

    def undo_external_reply(
        self,
        campaign_id: str,
        contact_id: str,
        reply_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> ExternalRepliesChanged:
        """Undo a recorded external reply and lift only the pauses it made.

        Repeating it changes nothing. Requires the ``WRITE_CAMPAIGNS``
        permission.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            reply_id: The reply's id: ``external_reply.id`` on a row of
                ``client.contacts.list_campaigns(contact_id)``.
        """
        return self._delete(
            f"/campaigns/{campaign_id}/leads/{contact_id}/external-reply/{reply_id}",
            cast_to=ExternalRepliesChanged,
            options=options,
        )

    def placement_monitor(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> PlacementMonitorEnvelope:
        """Get the campaign's scheduled placement test.

        ``data`` is ``None`` when the campaign has none. Requires the
        ``read_campaigns`` scope.
        """
        return self._get(
            f"/campaigns/{campaign_id}/placement-monitor",
            cast_to=PlacementMonitorEnvelope,
            options=options,
        )

    def put_placement_monitor(
        self,
        campaign_id: str,
        *,
        enabled: NotGivenOr[bool] = NOT_GIVEN,
        interval_days: NotGivenOr[int] = NOT_GIVEN,
        panel: NotGivenOr[str] = NOT_GIVEN,
        alert_below: NotGivenOr[int] = NOT_GIVEN,
        pause_on_alert: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> PlacementMonitorEnvelope:
        """Create or update the campaign's scheduled placement test.

        A field left out keeps its stored value, or the default on a new
        monitor. Putting the same body twice lands on the same state. Requires
        the ``send_campaigns`` scope.

        Args:
            campaign_id: The campaign.
            enabled: Whether the monitor runs.
            interval_days: Days between tests, 1 to 30 (default 7).
            panel: ``instance`` (default), ``workspace`` or ``cloud``.
            alert_below: Alert when the inbox rate falls below this percent,
                0 to 100 (default 70).
            pause_on_alert: Pause the campaign when the alert fires.
        """
        return self._put(
            f"/campaigns/{campaign_id}/placement-monitor",
            cast_to=PlacementMonitorEnvelope,
            body=_monitor_body(
                enabled=enabled,
                interval_days=interval_days,
                panel=panel,
                alert_below=alert_below,
                pause_on_alert=pause_on_alert,
            ),
            options=options,
        )

    def delete_placement_monitor(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> PlacementMonitorDeleted:
        """Remove the campaign's scheduled placement test.

        Requires the ``send_campaigns`` scope.
        """
        return self._delete(
            f"/campaigns/{campaign_id}/placement-monitor",
            cast_to=PlacementMonitorDeleted,
            options=options,
        )

    def sender_capacity(
        self,
        *,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        priority: NotGivenOr[str] = NOT_GIVEN,
        allocation_mode: NotGivenOr[str] = NOT_GIVEN,
        allocation_weight: NotGivenOr[int] = NOT_GIVEN,
        reserved_slots: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SenderCapacity:
        """See how mailboxes' daily capacity is shared between campaigns.

        Pass *account_id* for one mailbox, *campaign_id* for a campaign's
        pool, or both for one mailbox of that pool. With *campaign_id* the
        campaign is assumed to be active, and the sharing settings preview a
        change without saving it; save it with :meth:`update`. Requires the
        ``READ_CAMPAIGNS`` permission.

        Args:
            account_id: The mailbox.
            campaign_id: The campaign.
            priority: Preview this priority, as on :meth:`create`.
            allocation_mode: Preview this mode, as on :meth:`create`.
            allocation_weight: Preview this weight, as on :meth:`create`.
            reserved_slots: Preview this reservation, as on :meth:`create`.
        """
        return self._get(
            "/campaigns/sender-capacity",
            cast_to=SenderCapacity,
            query={
                "account_id": account_id,
                "campaign_id": campaign_id,
                "priority": priority,
                "allocation_mode": allocation_mode,
                "allocation_weight": allocation_weight,
                "reserved_slots": reserved_slots,
            },
            options=options,
        )

    def send_plan(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignSendPlan:
        """Get today's sending plan: what will go out and every limit that
        decided it.

        Read through the scheduler's own gates, so the plan cannot promise a
        volume the send path would refuse. Requires the ``read_campaigns``
        scope.
        """
        return self._get(
            f"/campaigns/{campaign_id}/send-plan",
            cast_to=CampaignSendPlan,
            options=options,
        )

    def warmup_placement(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignWarmupPlacement:
        """Get where each arm of the campaign's opening steps landed when
        warmup carried it over the last 30 days.

        Requires the ``read_campaigns`` scope.
        """
        return self._get(
            f"/campaigns/{campaign_id}/warmup-placement",
            cast_to=CampaignWarmupPlacement,
            options=options,
        )

    def review(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignReviewSummary:
        """Get the campaign's review readiness report.

        Counts leads by review state, lists the fields the emails print that
        unstarted leads have empty, and reports how much of the first email's
        AI copy is written ahead. Requires the ``read_campaigns`` scope.
        """
        return self._get(
            f"/campaigns/{campaign_id}/review",
            cast_to=CampaignReviewSummary,
            options=options,
        )

    def set_review(
        self,
        campaign_id: str,
        *,
        enabled: bool,
        options: RequestOptions | None = None,
    ) -> CampaignReviewChange:
        """Turn review mode on or off.

        With review on, each new lead is held until a member approves it, so
        nothing goes out to it before then. Turning it on holds the leads not
        yet emailed; turning it off approves every waiting lead, which puts
        mail in motion. The request states an absolute mode, so a retry
        changes nothing more.

        Requires the ``write_campaigns`` scope, and ``send_campaigns`` as well
        to turn review off.
        """
        return self._put(
            f"/campaigns/{campaign_id}/review",
            cast_to=CampaignReviewChange,
            body={"enabled": enabled},
            options=options,
        )

    def list_review_leads(
        self,
        campaign_id: str,
        *,
        status: NotGivenOr[str] = NOT_GIVEN,
        missing: NotGivenOr[str] = NOT_GIVEN,
        q: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[CampaignReviewLead]:
        """List the campaign's leads with their review state (auto-paginating).

        Ordered by email address. Requires the ``read_campaigns`` and
        ``read_contacts`` scopes.

        Args:
            status: ``all`` (the default), ``waiting``, ``ready``, ``held`` or
                ``started``.
            missing: Keep leads with this field empty: ``FirstName``,
                ``LastName``, ``Company`` or ``Phone``.
            q: Search the lead's email, name and company.
            limit: Page size.
        """
        return self._get_api_list(
            f"/campaigns/{campaign_id}/review/leads",
            model=CampaignReviewLead,
            query={
                "status": status,
                "missing": missing,
                "q": q,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    def approve_review_leads(
        self,
        campaign_id: str,
        *,
        contact_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        select_all: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignReviewChange:
        """Approve waiting leads so their first email can go out.

        Approving a lead that is not waiting changes nothing, so a retry of a
        ``contact_ids`` call is safe. With ``select_all=True`` a fresh call
        also approves leads that started waiting since the first one; the
        SDK's own retries reuse one idempotency key, and to retry by hand
        pass the same ``options={"idempotency_key": ...}`` both times. A
        ``409`` ``idempotency_outcome_unknown`` means the first attempt may
        already have approved leads and the same key only repeats that
        answer. The counts in :meth:`review` cannot say which leads those
        were, so reconcile the ``contact_ids`` you sent with
        :meth:`list_review_leads` and approve only the ones still waiting. A
        fresh ``select_all`` call is a new approval of whoever is waiting now
        (see the retries guide).
        Requires the ``send_campaigns`` scope.

        Args:
            contact_ids: The leads to approve.
            select_all: Approve every waiting lead instead (sent as ``all``).
        """
        body = drop_not_given(
            {
                "contact_ids": (
                    NOT_GIVEN
                    if isinstance(contact_ids, NotGiven)
                    else list(contact_ids)
                ),
                "all": select_all,
            }
        )
        return self._post(
            f"/campaigns/{campaign_id}/review/approve",
            cast_to=CampaignReviewChange,
            body=body,
            options=options,
        )

    def reopen_review_leads(
        self,
        campaign_id: str,
        *,
        contact_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignReviewChange:
        """Put leads not yet emailed back into review.

        Reopening a lead that is already waiting changes nothing, so a retry
        is safe. To hold every lead, turn review on with :meth:`set_review`.
        Requires the ``write_campaigns`` scope.
        """
        return self._post(
            f"/campaigns/{campaign_id}/review/reopen",
            cast_to=CampaignReviewChange,
            body={"contact_ids": list(contact_ids)},
            options=options,
        )

    def write_review_ai(
        self,
        campaign_id: str,
        *,
        step_id: NotGivenOr[str] = NOT_GIVEN,
        contact_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        waiting_only: NotGivenOr[bool] = NOT_GIVEN,
        after: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignReviewWriteResult:
        """Write AI copy ahead for one pass of leads still missing it.

        Each pass skips what is already written, so a retry charges nothing
        twice. Call it again with the returned ``next`` as ``after`` while
        ``remaining`` is above zero. AI usage is charged to the workspace
        balance; a pass that runs out stops early and names why in
        ``stopped``.

        Requires the ``write_campaigns`` scope, and the member's ``use_ai``.

        Args:
            step_id: The email step to write (the first email when omitted).
            contact_ids: Only these leads. Omit it to write every lead; an
                empty list is refused.
            waiting_only: Only leads waiting for review.
            after: The previous pass's ``next`` cursor.
        """
        body = drop_not_given(
            {
                "step_id": step_id,
                "contact_ids": (
                    NOT_GIVEN
                    if isinstance(contact_ids, NotGiven)
                    else list(contact_ids)
                ),
                "waiting_only": waiting_only,
                "after": after,
            }
        )
        return self._post(
            f"/campaigns/{campaign_id}/review/write",
            cast_to=CampaignReviewWriteResult,
            body=body,
            options=options,
        )

    def lead_emails(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> LeadEmails:
        """Render every email step for one lead, as it will be sent.

        Requires the ``read_campaigns`` and ``read_contacts`` scopes.
        """
        return self._get(
            f"/campaigns/{campaign_id}/leads/{contact_id}/emails",
            cast_to=LeadEmails,
            options=options,
        )

    def personalize_lead_email(
        self,
        campaign_id: str,
        contact_id: str,
        step_id: str,
        *,
        subject: str,
        body_html: str,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> LeadStepOverride:
        """Store this lead's own copy of one email step.

        It replaces the step's copy for this lead only, as a whole, so a retry
        lands on the same row. A step already sent to the lead is refused with
        ``lead_step_sent``. Requires the ``write_campaigns`` and
        ``read_contacts`` scopes.

        Args:
            subject: The subject (ignored for a threaded follow-up).
            body_html: The HTML body. Merge tags and AI blocks still render.
            body_plain: The plain-text body.
        """
        return self._put(
            f"/campaigns/{campaign_id}/leads/{contact_id}/emails/{step_id}",
            cast_to=LeadStepOverride,
            body=drop_not_given(
                {"subject": subject, "body_html": body_html, "body_plain": body_plain}
            ),
            options=options,
        )

    def reset_lead_email(
        self,
        campaign_id: str,
        contact_id: str,
        step_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> None:
        """Drop this lead's own copy, so the step's copy goes out again.

        Resetting a copy that is not there succeeds. Requires the
        ``write_campaigns`` and ``read_contacts`` scopes.
        """
        return self._delete(
            f"/campaigns/{campaign_id}/leads/{contact_id}/emails/{step_id}",
            cast_to=type(None),
            options=options,
        )

    def write_lead_email_ai(
        self,
        campaign_id: str,
        contact_id: str,
        step_id: str,
        *,
        rewrite: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> LeadEmails:
        """Write one lead's AI copy for one step now, and return their emails.

        The copy is kept where the send reads it, so a retry writes and
        charges nothing more. ``rewrite=True`` replaces copy already written
        and is charged again. Requires the ``write_campaigns`` and
        ``read_contacts`` scopes, and the member's ``use_ai``.
        """
        body = drop_not_given({"rewrite": rewrite})
        return self._post(
            f"/campaigns/{campaign_id}/leads/{contact_id}/emails/{step_id}/write",
            cast_to=LeadEmails,
            body=body or None,
            options=options,
        )


class AsyncCampaigns(AsyncAPIResource):
    """Asynchronous ``campaigns`` resource."""

    # -- campaign records ----------------------------------------------------
    async def create(
        self,
        *,
        name: str,
        kind: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        stop_on_reply: NotGivenOr[bool] = NOT_GIVEN,
        stop_on_meeting: NotGivenOr[bool] = NOT_GIVEN,
        stop_on_company_reply: NotGivenOr[bool] = NOT_GIVEN,
        exclude_contacted: NotGivenOr[bool] = NOT_GIVEN,
        max_per_company: NotGivenOr[int] = NOT_GIVEN,
        priority: NotGivenOr[str] = NOT_GIVEN,
        allocation_mode: NotGivenOr[str] = NOT_GIVEN,
        allocation_weight: NotGivenOr[int] = NOT_GIVEN,
        reserved_slots: NotGivenOr[int] = NOT_GIVEN,
        open_tracking: NotGivenOr[bool] = NOT_GIVEN,
        link_tracking: NotGivenOr[bool] = NOT_GIVEN,
        text_only: NotGivenOr[bool] = NOT_GIVEN,
        daily_limit: NotGivenOr[int] = NOT_GIVEN,
        unsubscribe_header: NotGivenOr[bool] = NOT_GIVEN,
        risky_emails: NotGivenOr[bool] = NOT_GIVEN,
        unsubscribe_mode: NotGivenOr[str] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        start_date: NotGivenOr[str] = NOT_GIVEN,
        end_date: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        timezone_mode: NotGivenOr[str] = NOT_GIVEN,
        days: NotGivenOr[int] = NOT_GIVEN,
        start_time: NotGivenOr[str] = NOT_GIVEN,
        end_time: NotGivenOr[str] = NOT_GIVEN,
        schedule_windows: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        email_tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        folders: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        contact_order_by: NotGivenOr[str] = NOT_GIVEN,
        contact_order_dir: NotGivenOr[str] = NOT_GIVEN,
        contact_order_field: NotGivenOr[str] = NOT_GIVEN,
        sender_strategy: NotGivenOr[str] = NOT_GIVEN,
        rotation_mode: NotGivenOr[str] = NOT_GIVEN,
        follow_up_sender: NotGivenOr[str] = NOT_GIVEN,
        ramp_enabled: NotGivenOr[bool] = NOT_GIVEN,
        ramp_start: NotGivenOr[int] = NOT_GIVEN,
        ramp_increment: NotGivenOr[int] = NOT_GIVEN,
        ramp_ceiling: NotGivenOr[int] = NOT_GIVEN,
        warmup_graduation: NotGivenOr[bool] = NOT_GIVEN,
        esp_match_mode: NotGivenOr[str] = NOT_GIVEN,
        esp_rules: NotGivenOr[Mapping[str, Mapping[str, Any]]] = NOT_GIVEN,
        max_new_leads_per_day: NotGivenOr[int] = NOT_GIVEN,
        prioritize_new_leads: NotGivenOr[bool] = NOT_GIVEN,
        entry_delay_minutes: NotGivenOr[int] = NOT_GIVEN,
        continuous: NotGivenOr[bool] = NOT_GIVEN,
        tracking_domain: NotGivenOr[str] = NOT_GIVEN,
        utm_tracking: NotGivenOr[bool] = NOT_GIVEN,
        utm_source: NotGivenOr[str] = NOT_GIVEN,
        utm_medium: NotGivenOr[str] = NOT_GIVEN,
        utm_campaign: NotGivenOr[str] = NOT_GIVEN,
        guardrail_enabled: NotGivenOr[bool] = NOT_GIVEN,
        guardrail_bounce_rate_max: NotGivenOr[float] = NOT_GIVEN,
        guardrail_complaint_rate_max: NotGivenOr[float] = NOT_GIVEN,
        guardrail_reply_rate_min: NotGivenOr[float] = NOT_GIVEN,
        guardrail_min_sample: NotGivenOr[int] = NOT_GIVEN,
        guardrail_window_days: NotGivenOr[int] = NOT_GIVEN,
        steps: NotGivenOr[Sequence[Mapping[str, Any]]] = NOT_GIVEN,
        variants: NotGivenOr[Sequence[Mapping[str, Any]]] = NOT_GIVEN,
        senders: NotGivenOr[Sequence[Mapping[str, Any]]] = NOT_GIVEN,
        advanced_overrides: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> Campaign:
        """Create a campaign.

        Only *name* is required; every other field falls back to a sane
        default, so a minimal ``create(name=...)`` produces a usable draft.

        Args:
            name: A human-readable name for the campaign.
            kind: Retired. Current servers ignore it (one-time emails were
                removed); it is kept so existing calls keep working.
            description: An optional longer description.
            stop_on_reply: Stop sequencing a contact once they reply.
            stop_on_meeting: Stop sequencing a contact once they book a meeting
                (on by default).
            stop_on_company_reply: Also stop a lead when someone else on its email
                domain writes to a mailbox that emailed the lead (off by default).
                Personal mail domains and automatic replies never count.
            exclude_contacted: Skip contacts another campaign in the workspace
                already reached or reserved (off by default).
            max_per_company: Cap the distinct people reached per company across
                the workspace's campaigns, 0 to 10000; ``0`` is no cap.
            priority: ``high``, ``normal`` or ``low``. Breaks ties and sets the
                automatic weight when campaigns share a mailbox.
            allocation_mode: How shared mailboxes are split: ``smart``,
                ``weighted`` or ``reserved``.
            allocation_weight: 1 to 100 for weighted sharing; ``0`` derives it
                from *priority*.
            reserved_slots: Slots held per mailbox, 0 to 1000, when capacity
                allows.
            open_tracking: Enable open tracking.
            link_tracking: Enable link/click tracking.
            text_only: Send plain text only.
            daily_limit: Max emails per day across the campaign.
            unsubscribe_header: Add a ``List-Unsubscribe`` header.
            risky_emails: Allow sending to addresses flagged as risky.
            unsubscribe_mode: The in-body opt-out appended after the signature:
                ``inherit`` (the workspace default), ``text``, ``link`` or ``off``.
            cc: Addresses to CC on every send.
            bcc: Addresses to BCC on every send.
            start_date: RFC 3339 date the campaign may start sending.
            end_date: RFC 3339 date the campaign stops sending.
            timezone: IANA timezone the schedule is interpreted in.
            timezone_mode: Whose clock the sending windows are read on:
                ``campaign`` (default) or ``recipient`` (each lead's own
                timezone, worked out from their record; a lead nothing places
                uses the campaign's). Check the split first with
                :meth:`lead_timezones`.
            days: Weekday bitmask for the sending window.
            start_time: Daily window start (``"HH:MM"``).
            end_time: Daily window end (``"HH:MM"``).
            schedule_windows: Per-day windows; supersedes
                *days*/*start_time*/*end_time*.
            email_tags: Mailbox tags to draw senders from.
            folders: Folder ids to file the campaign under.
            contact_order_by: Which contact ordering leads are drawn in.
            contact_order_dir: ``asc`` or ``desc``.
            contact_order_field: A custom field to order by.
            sender_strategy: ``tags`` (senders resolved from *email_tags*) or
                ``explicit`` (the campaign's own sender pool).
            rotation_mode: How volume spreads across the chosen mailboxes.
            follow_up_sender: Which mailbox a lead's follow-ups leave from:
                ``same`` (default, the mailbox that sent the first email),
                ``same_domain`` (rotate among mailboxes on that domain) or
                ``rotate`` (place each step through the rotation like a first
                email).
            ramp_enabled: Ramp the campaign's daily volume up over time.
            ramp_start: The first day's ramp ceiling.
            ramp_increment: How much the ramp ceiling rises each day.
            ramp_ceiling: Where the ramp stops rising.
            warmup_graduation: Hold mailboxes whose warmup is running or paused
                to the reply-earned ceiling in this campaign (5 a day plus one
                for each lead who replied in the last seven days). Defaults to
                ``True``; ``False`` leaves the mailbox caps, ``daily_limit`` and
                the ramp in charge.
            esp_match_mode: ESP matching: ``off``, ``prefer`` or ``strict``.
            esp_rules: Rules per recipient provider, over *esp_match_mode*, as
                ``{provider: {"action", "senders", "mailboxes",
                "daily_limit"}}``. A provider is ``google``, ``microsoft``,
                ``other`` or one mail host such as ``yahoo``. ``action`` is
                ``default``, ``any``, ``prefer``, ``only``, ``never`` or
                ``skip``. The object replaces every stored rule; ``{}``
                removes them.
            max_new_leads_per_day: New-lead throttle; ``0`` is unlimited.
            prioritize_new_leads: Accepted for compatibility; due follow-ups
                take precedence.
            entry_delay_minutes: Hold a contact's first email back this many
                minutes after they enter the campaign; ``0`` sends at once.
            continuous: Keep the campaign active when it runs out of leads: it waits,
                idle, for more instead of finishing.
            tracking_domain: A campaign-scoped tracking domain, honored once verified.
            utm_tracking: Append UTM parameters to every link in the body.
            utm_source: The ``utm_source`` value (default ``"warmbly"``).
            utm_medium: The ``utm_medium`` value (default ``"email"``).
            utm_campaign: The ``utm_campaign`` value (default: the campaign name).
            guardrail_enabled: Auto-pause the campaign the moment a rate band is
                breached.
            guardrail_bounce_rate_max: Pause at or above this bounce rate; ``0``
                disables the rule.
            guardrail_complaint_rate_max: Pause at or above this complaint rate; ``0``
                disables the rule.
            guardrail_reply_rate_min: Pause *below* this reply rate; ``0`` disables the
                rule.
            guardrail_min_sample: The smallest sample a guardrail rule will act on.
            guardrail_window_days: The rolling window the rates are measured over.
            steps: Initial sequence steps, in order; they can also be added later with
                :meth:`create_step`. A step may carry its own ``variants``
                (``name``, ``weight``, ``subject``, ``body_html``,
                ``body_plain``, ``is_control``) to split that email.
            variants: Legacy campaign-wide A/B variants. Use a step's own
                ``variants`` to split one email.
            senders: The explicit sender pool, for ``sender_strategy="explicit"``.
            advanced_overrides: Per-campaign overrides of the organization's outreach
                settings.
        """
        return await self._post(
            "/campaigns",
            cast_to=Campaign,
            body=_campaign_body(
                for_create=True,
                name=name,
                kind=kind,
                description=description,
                stop_on_reply=stop_on_reply,
                stop_on_meeting=stop_on_meeting,
                stop_on_company_reply=stop_on_company_reply,
                exclude_contacted=exclude_contacted,
                max_per_company=max_per_company,
                priority=priority,
                allocation_mode=allocation_mode,
                allocation_weight=allocation_weight,
                reserved_slots=reserved_slots,
                open_tracking=open_tracking,
                link_tracking=link_tracking,
                text_only=text_only,
                daily_limit=daily_limit,
                unsubscribe_header=unsubscribe_header,
                risky_emails=risky_emails,
                unsubscribe_mode=unsubscribe_mode,
                cc=cc,
                bcc=bcc,
                start_date=start_date,
                end_date=end_date,
                timezone=timezone,
                timezone_mode=timezone_mode,
                days=days,
                start_time=start_time,
                end_time=end_time,
                schedule_windows=schedule_windows,
                email_tags=email_tags,
                folders=folders,
                contact_order_by=contact_order_by,
                contact_order_dir=contact_order_dir,
                contact_order_field=contact_order_field,
                sender_strategy=sender_strategy,
                rotation_mode=rotation_mode,
                follow_up_sender=follow_up_sender,
                ramp_enabled=ramp_enabled,
                ramp_start=ramp_start,
                ramp_increment=ramp_increment,
                ramp_ceiling=ramp_ceiling,
                warmup_graduation=warmup_graduation,
                esp_match_mode=esp_match_mode,
                esp_rules=esp_rules,
                max_new_leads_per_day=max_new_leads_per_day,
                prioritize_new_leads=prioritize_new_leads,
                entry_delay_minutes=entry_delay_minutes,
                continuous=continuous,
                tracking_domain=tracking_domain,
                utm_tracking=utm_tracking,
                utm_source=utm_source,
                utm_medium=utm_medium,
                utm_campaign=utm_campaign,
                guardrail_enabled=guardrail_enabled,
                guardrail_bounce_rate_max=guardrail_bounce_rate_max,
                guardrail_complaint_rate_max=guardrail_complaint_rate_max,
                guardrail_reply_rate_min=guardrail_reply_rate_min,
                guardrail_min_sample=guardrail_min_sample,
                guardrail_window_days=guardrail_window_days,
                steps=steps,
                variants=variants,
                senders=senders,
                advanced_overrides=advanced_overrides,
            ),
            options=options,
        )

    def list(
        self,
        *,
        q: NotGivenOr[str] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        folder: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[Campaign]:
        """List campaigns (auto-paginating).

        Args:
            q: Search string matched against the campaign name.
            status: Restrict to one status.
            folder: Restrict to one folder id.
        """
        return self._get_api_list(
            "/campaigns",
            model=Campaign,
            query={
                "q": q,
                "status": status,
                "folder": folder,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    async def overview(
        self, *, options: RequestOptions | None = None
    ) -> CampaignsOverview:
        """Return status-bucket counts and per-folder totals."""
        return await self._get(
            "/campaigns-overview", cast_to=CampaignsOverview, options=options
        )

    async def estimate(
        self,
        *,
        segment_ids: Sequence[str] = (),
        email_tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        daily_limit: NotGivenOr[int] = NOT_GIVEN,
        days: NotGivenOr[int] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        start_date: NotGivenOr[str] = NOT_GIVEN,
        start_time: NotGivenOr[str] = NOT_GIVEN,
        end_time: NotGivenOr[str] = NOT_GIVEN,
        step_waits: NotGivenOr[Sequence[int]] = NOT_GIVEN,
        warmup_graduation: NotGivenOr[bool] = NOT_GIVEN,
        ramp_enabled: NotGivenOr[bool] = NOT_GIVEN,
        ramp_start: NotGivenOr[int] = NOT_GIVEN,
        ramp_increment: NotGivenOr[int] = NOT_GIVEN,
        ramp_ceiling: NotGivenOr[int] = NOT_GIVEN,
        priority: NotGivenOr[str] = NOT_GIVEN,
        allocation_mode: NotGivenOr[str] = NOT_GIVEN,
        allocation_weight: NotGivenOr[int] = NOT_GIVEN,
        reserved_slots: NotGivenOr[int] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignEstimate:
        """Project an audience against a sender pool before a campaign exists.

        Answers "how many people is this, and how long will reaching them
        take" without writing anything.

        Args:
            segment_ids: The segments making up the audience. May be empty
                when *campaign_id* names a saved campaign that already has
                leads.
            email_tag_ids: Mailbox tags the senders would be drawn from.
            daily_limit: The per-campaign daily cap to project under.
            days: Weekday bitmask for the sending window.
            timezone: IANA timezone the schedule is interpreted in.
            start_date: RFC 3339 date sending would start.
            start_time: Daily sending window start (``"HH:MM"``); defaults to
                the scheduler's window.
            end_time: Daily sending window end (``"HH:MM"``).
            step_waits: Each follow-up's ``wait_after`` in days, in order, at
                most 30. Empty is a single email.
            warmup_graduation: Project under the warmup graduation ceiling, as
                on create. Defaults to the saved campaign's, else ``True``.
            ramp_enabled: Project a ramp schedule, as on create.
            ramp_start: The ramp's first-day volume, as on create.
            ramp_increment: The ramp's daily increase, as on create.
            ramp_ceiling: The ramp's ceiling, as on create. Unsent ramp fields
                come from the saved campaign, else a new campaign's defaults.
            priority: Priority on shared mailboxes, as on create.
            allocation_mode: How shared mailboxes are split, as on create.
            allocation_weight: The weight for weighted sharing, as on create.
            reserved_slots: Slots held per mailbox, as on create.
            campaign_id: Project a saved campaign, filling anything not sent
                from it.
        """
        return await self._post(
            "/campaigns-estimate",
            cast_to=CampaignEstimate,
            body=drop_not_given(
                {
                    "segment_ids": list(segment_ids),
                    "email_tag_ids": email_tag_ids,
                    "daily_limit": daily_limit,
                    "days": days,
                    "timezone": timezone,
                    "start_date": start_date,
                    "start_time": start_time,
                    "end_time": end_time,
                    "step_waits": step_waits,
                    "warmup_graduation": warmup_graduation,
                    "ramp_enabled": ramp_enabled,
                    "ramp_start": ramp_start,
                    "ramp_increment": ramp_increment,
                    "ramp_ceiling": ramp_ceiling,
                    "priority": priority,
                    "allocation_mode": allocation_mode,
                    "allocation_weight": allocation_weight,
                    "reserved_slots": reserved_slots,
                    "campaign_id": campaign_id,
                }
            ),
            options=options,
        )

    async def preview_template(
        self,
        *,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        contact: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        step_id: NotGivenOr[str] = NOT_GIVEN,
        saved_copy: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignTemplatePreview:
        """Render subject/body exactly as the send path would. No side effects.

        Args:
            subject: The subject template.
            body_html: The HTML body template.
            body_plain: The plain-text body template.
            contact: Overrides for the sample contact the preview renders
                against (``first_name``, ``last_name``, ``email``, ``company``,
                ``phone``, ``custom_fields``).
            contact_id: A real contact of the organization to render for,
                instead of the built-in sample. Needs ``read_contacts``.
            campaign_id: The campaign whose opt-out footer, plain-text setting
                and attachments apply.
            account_id: The mailbox whose signature applies, and which is
                reported back as the sender.
            step_id: The step being previewed, so the attachment list is the
                one that step actually sends. Omitted lists the campaign-wide
                files only.
            saved_copy: Render the saved step as *contact_id* will receive it,
                with their own edit or A/B arm, instead of the templates
                passed here. Needs *campaign_id*, *step_id* and *contact_id*,
                and no *contact* overrides.
        """
        return await self._post(
            "/campaign-template-preview",
            cast_to=CampaignTemplatePreview,
            body=drop_not_given(
                {
                    "subject": subject,
                    "body_html": body_html,
                    "body_plain": body_plain,
                    "contact": contact,
                    "contact_id": contact_id,
                    "campaign_id": campaign_id,
                    "account_id": account_id,
                    "step_id": step_id,
                    "saved_copy": saved_copy,
                }
            ),
            options=options,
        )

    async def retrieve(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> Campaign:
        """Retrieve a single campaign by id."""
        return await self._get(
            f"/campaigns/{campaign_id}", cast_to=Campaign, options=options
        )

    async def update(
        self,
        campaign_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        status: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        stop_on_reply: NotGivenOr[bool] = NOT_GIVEN,
        stop_on_meeting: NotGivenOr[bool] = NOT_GIVEN,
        stop_on_company_reply: NotGivenOr[bool] = NOT_GIVEN,
        exclude_contacted: NotGivenOr[bool] = NOT_GIVEN,
        max_per_company: NotGivenOr[int] = NOT_GIVEN,
        priority: NotGivenOr[str] = NOT_GIVEN,
        allocation_mode: NotGivenOr[str] = NOT_GIVEN,
        allocation_weight: NotGivenOr[int] = NOT_GIVEN,
        reserved_slots: NotGivenOr[int] = NOT_GIVEN,
        open_tracking: NotGivenOr[bool] = NOT_GIVEN,
        link_tracking: NotGivenOr[bool] = NOT_GIVEN,
        text_only: NotGivenOr[bool] = NOT_GIVEN,
        daily_limit: NotGivenOr[int] = NOT_GIVEN,
        unsubscribe_header: NotGivenOr[bool] = NOT_GIVEN,
        risky_emails: NotGivenOr[bool] = NOT_GIVEN,
        unsubscribe_mode: NotGivenOr[str] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        start_date: NotGivenOr[str] = NOT_GIVEN,
        end_date: NotGivenOr[str] = NOT_GIVEN,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        timezone_mode: NotGivenOr[str] = NOT_GIVEN,
        days: NotGivenOr[int] = NOT_GIVEN,
        start_time: NotGivenOr[str] = NOT_GIVEN,
        end_time: NotGivenOr[str] = NOT_GIVEN,
        schedule_windows: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        email_tags: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        folders: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        contact_order_by: NotGivenOr[str] = NOT_GIVEN,
        contact_order_dir: NotGivenOr[str] = NOT_GIVEN,
        contact_order_field: NotGivenOr[str] = NOT_GIVEN,
        sender_strategy: NotGivenOr[str] = NOT_GIVEN,
        rotation_mode: NotGivenOr[str] = NOT_GIVEN,
        follow_up_sender: NotGivenOr[str] = NOT_GIVEN,
        ramp_enabled: NotGivenOr[bool] = NOT_GIVEN,
        ramp_start: NotGivenOr[int] = NOT_GIVEN,
        ramp_increment: NotGivenOr[int] = NOT_GIVEN,
        ramp_ceiling: NotGivenOr[int] = NOT_GIVEN,
        warmup_graduation: NotGivenOr[bool] = NOT_GIVEN,
        esp_match_mode: NotGivenOr[str] = NOT_GIVEN,
        esp_rules: NotGivenOr[Mapping[str, Mapping[str, Any]]] = NOT_GIVEN,
        max_new_leads_per_day: NotGivenOr[int] = NOT_GIVEN,
        prioritize_new_leads: NotGivenOr[bool] = NOT_GIVEN,
        entry_delay_minutes: NotGivenOr[int] = NOT_GIVEN,
        continuous: NotGivenOr[bool] = NOT_GIVEN,
        tracking_domain: NotGivenOr[str] = NOT_GIVEN,
        utm_tracking: NotGivenOr[bool] = NOT_GIVEN,
        utm_source: NotGivenOr[str] = NOT_GIVEN,
        utm_medium: NotGivenOr[str] = NOT_GIVEN,
        utm_campaign: NotGivenOr[str] = NOT_GIVEN,
        guardrail_enabled: NotGivenOr[bool] = NOT_GIVEN,
        guardrail_bounce_rate_max: NotGivenOr[float] = NOT_GIVEN,
        guardrail_complaint_rate_max: NotGivenOr[float] = NOT_GIVEN,
        guardrail_reply_rate_min: NotGivenOr[float] = NOT_GIVEN,
        guardrail_min_sample: NotGivenOr[int] = NOT_GIVEN,
        guardrail_window_days: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> Campaign:
        """Update a campaign.

        The explicit sender *list* is edited with :meth:`set_senders`; only the
        strategy and rotation toggles ride this call.

        Args:
            campaign_id: The campaign id.
            name: A new name for the campaign.
            status: The campaign status to move to. Changing it to anything but
                ``paused`` or ``draft`` also needs the ``SEND_CAMPAIGNS``
                permission; prefer :meth:`start` and :meth:`stop`.
            description: An optional longer description.
            stop_on_reply: Stop sequencing a contact once they reply.
            stop_on_meeting: Stop sequencing a contact once they book a meeting
                (on by default).
            stop_on_company_reply: Also stop a lead when someone else on its email
                domain writes to a mailbox that emailed the lead (off by default).
                Personal mail domains and automatic replies never count.
            exclude_contacted: Skip contacts another campaign in the workspace
                already reached or reserved (off by default).
            max_per_company: Cap the distinct people reached per company across
                the workspace's campaigns, 0 to 10000; ``0`` is no cap.
            priority: ``high``, ``normal`` or ``low``. Breaks ties and sets the
                automatic weight when campaigns share a mailbox.
            allocation_mode: How shared mailboxes are split: ``smart``,
                ``weighted`` or ``reserved``.
            allocation_weight: 1 to 100 for weighted sharing; ``0`` derives it
                from *priority*.
            reserved_slots: Slots held per mailbox, 0 to 1000, when capacity
                allows.
            open_tracking: Enable open tracking.
            link_tracking: Enable link/click tracking.
            text_only: Send plain text only.
            daily_limit: Max emails per day across the campaign.
            unsubscribe_header: Add a ``List-Unsubscribe`` header.
            risky_emails: Allow sending to addresses flagged as risky.
            unsubscribe_mode: The in-body opt-out appended after the signature:
                ``inherit`` (the workspace default), ``text``, ``link`` or ``off``.
            cc: Addresses to CC on every send.
            bcc: Addresses to BCC on every send.
            start_date: RFC 3339 date the campaign may start sending.
            end_date: RFC 3339 date the campaign stops sending.
            timezone: IANA timezone the schedule is interpreted in.
            timezone_mode: Whose clock the sending windows are read on:
                ``campaign`` (default) or ``recipient`` (each lead's own
                timezone, worked out from their record; a lead nothing places
                uses the campaign's). Check the split first with
                :meth:`lead_timezones`.
            days: Weekday bitmask for the sending window.
            start_time: Daily window start (``"HH:MM"``).
            end_time: Daily window end (``"HH:MM"``).
            schedule_windows: Per-day windows; supersedes
                *days*/*start_time*/*end_time*.
            email_tags: Mailbox tags to draw senders from.
            folders: Folder ids to file the campaign under.
            contact_order_by: Which contact ordering leads are drawn in.
            contact_order_dir: ``asc`` or ``desc``.
            contact_order_field: A custom field to order by.
            sender_strategy: ``tags`` (senders resolved from *email_tags*) or
                ``explicit`` (the campaign's own sender pool).
            rotation_mode: How volume spreads across the chosen mailboxes.
            follow_up_sender: Which mailbox a lead's follow-ups leave from:
                ``same`` (default, the mailbox that sent the first email),
                ``same_domain`` (rotate among mailboxes on that domain) or
                ``rotate`` (place each step through the rotation like a first
                email).
            ramp_enabled: Ramp the campaign's daily volume up over time.
            ramp_start: The first day's ramp ceiling.
            ramp_increment: How much the ramp ceiling rises each day.
            ramp_ceiling: Where the ramp stops rising.
            warmup_graduation: Hold mailboxes whose warmup is running or paused
                to the reply-earned ceiling in this campaign (5 a day plus one
                for each lead who replied in the last seven days). Defaults to
                ``True``; ``False`` leaves the mailbox caps, ``daily_limit`` and
                the ramp in charge.
            esp_match_mode: ESP matching: ``off``, ``prefer`` or ``strict``.
            esp_rules: Rules per recipient provider, over *esp_match_mode*, as
                ``{provider: {"action", "senders", "mailboxes",
                "daily_limit"}}``. A provider is ``google``, ``microsoft``,
                ``other`` or one mail host such as ``yahoo``. ``action`` is
                ``default``, ``any``, ``prefer``, ``only``, ``never`` or
                ``skip``. The object replaces every stored rule; ``{}``
                removes them.
            max_new_leads_per_day: New-lead throttle; ``0`` is unlimited.
            prioritize_new_leads: Accepted for compatibility; due follow-ups
                take precedence.
            entry_delay_minutes: Hold a contact's first email back this many
                minutes after they enter the campaign; ``0`` sends at once.
            continuous: Keep the campaign active when it runs out of leads: it waits,
                idle, for more instead of finishing.
            tracking_domain: A campaign-scoped tracking domain, honored once verified.
            utm_tracking: Append UTM parameters to every link in the body.
            utm_source: The ``utm_source`` value (default ``"warmbly"``).
            utm_medium: The ``utm_medium`` value (default ``"email"``).
            utm_campaign: The ``utm_campaign`` value (default: the campaign name).
            guardrail_enabled: Auto-pause the campaign the moment a rate band is
                breached.
            guardrail_bounce_rate_max: Pause at or above this bounce rate; ``0``
                disables the rule.
            guardrail_complaint_rate_max: Pause at or above this complaint rate; ``0``
                disables the rule.
            guardrail_reply_rate_min: Pause *below* this reply rate; ``0`` disables the
                rule.
            guardrail_min_sample: The smallest sample a guardrail rule will act on.
            guardrail_window_days: The rolling window the rates are measured over.
        """
        return await self._patch(
            f"/campaigns/{campaign_id}",
            cast_to=Campaign,
            body=_campaign_body(
                name=name,
                status=status,
                description=description,
                stop_on_reply=stop_on_reply,
                stop_on_meeting=stop_on_meeting,
                stop_on_company_reply=stop_on_company_reply,
                exclude_contacted=exclude_contacted,
                max_per_company=max_per_company,
                priority=priority,
                allocation_mode=allocation_mode,
                allocation_weight=allocation_weight,
                reserved_slots=reserved_slots,
                open_tracking=open_tracking,
                link_tracking=link_tracking,
                text_only=text_only,
                daily_limit=daily_limit,
                unsubscribe_header=unsubscribe_header,
                risky_emails=risky_emails,
                unsubscribe_mode=unsubscribe_mode,
                cc=cc,
                bcc=bcc,
                start_date=start_date,
                end_date=end_date,
                timezone=timezone,
                timezone_mode=timezone_mode,
                days=days,
                start_time=start_time,
                end_time=end_time,
                schedule_windows=schedule_windows,
                email_tags=email_tags,
                folders=folders,
                contact_order_by=contact_order_by,
                contact_order_dir=contact_order_dir,
                contact_order_field=contact_order_field,
                sender_strategy=sender_strategy,
                rotation_mode=rotation_mode,
                follow_up_sender=follow_up_sender,
                ramp_enabled=ramp_enabled,
                ramp_start=ramp_start,
                ramp_increment=ramp_increment,
                ramp_ceiling=ramp_ceiling,
                warmup_graduation=warmup_graduation,
                esp_match_mode=esp_match_mode,
                esp_rules=esp_rules,
                max_new_leads_per_day=max_new_leads_per_day,
                prioritize_new_leads=prioritize_new_leads,
                entry_delay_minutes=entry_delay_minutes,
                continuous=continuous,
                tracking_domain=tracking_domain,
                utm_tracking=utm_tracking,
                utm_source=utm_source,
                utm_medium=utm_medium,
                utm_campaign=utm_campaign,
                guardrail_enabled=guardrail_enabled,
                guardrail_bounce_rate_max=guardrail_bounce_rate_max,
                guardrail_complaint_rate_max=guardrail_complaint_rate_max,
                guardrail_reply_rate_min=guardrail_reply_rate_min,
                guardrail_min_sample=guardrail_min_sample,
                guardrail_window_days=guardrail_window_days,
            ),
            options=options,
        )

    async def delete(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignDeleted:
        """Delete a campaign."""
        return await self._delete(
            f"/campaigns/{campaign_id}", cast_to=CampaignDeleted, options=options
        )

    async def duplicate(
        self,
        campaign_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> Campaign:
        """Create a draft copy of a campaign's configuration.

        The copy carries the settings and the sequence, not the leads or the
        sending history.

        Args:
            campaign_id: The campaign to copy.
            name: A name for the copy. Omitted, the server derives one.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/duplicate",
            cast_to=Campaign,
            body=drop_not_given({"name": name}),
            options=options,
        )

    async def copy_to(
        self,
        campaign_id: str,
        *,
        organization_ids: Sequence[str],
        template_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> WorkspaceCopyResponse:
        """Copy a campaign into other workspaces you belong to, as drafts.

        The copy carries the configuration and sequence, not the leads or the
        sending history. Each destination is copied on its own: one refused
        or failed workspace does not stop the others, and its entry in the
        response says why. A destination is written only where you are an
        accepted, unrestricted member allowed to manage campaigns.

        Requires the ``READ_CAMPAIGNS`` permission on the source campaign.
        With an API key or OAuth token the key also needs
        ``WRITE_CAMPAIGNS`` (plus ``READ_TEMPLATES`` and ``WRITE_TEMPLATES``
        when ``template_ids`` is sent), and it reaches only its own
        workspace: ``organization_ids`` may then name only that workspace
        (the server answers ``403`` with
        ``cross_workspace_copy_requires_session`` otherwise). Copying across
        workspaces needs a signed-in dashboard session.

        Args:
            campaign_id: The campaign to copy.
            organization_ids: The destination workspaces, 1 to 10.
            template_ids: Reply templates of the source workspace to copy
                along with the campaign, up to 50.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/copy-to",
            cast_to=WorkspaceCopyResponse,
            body=drop_not_given(
                {
                    "organization_ids": list(organization_ids),
                    "template_ids": (
                        NOT_GIVEN
                        if isinstance(template_ids, NotGiven)
                        else list(template_ids)
                    ),
                }
            ),
            options=options,
        )

    async def lead_timezones(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignLeadTimezones:
        """Count a campaign's leads by the timezone their records resolve to.

        Use it to check the schedule against where the leads are before
        launch. Requires the ``READ_CAMPAIGNS`` permission.

        Args:
            campaign_id: The campaign to inspect.
        """
        return await self._get(
            f"/campaigns/{campaign_id}/lead-timezones",
            cast_to=CampaignLeadTimezones,
            options=options,
        )

    # -- advanced settings ---------------------------------------------------
    async def retrieve_advanced(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignAdvanced:
        """Retrieve a campaign's overrides of the org's outreach settings."""
        return await self._get(
            f"/campaigns/{campaign_id}/advanced",
            cast_to=CampaignAdvanced,
            options=options,
        )

    async def update_advanced(
        self,
        campaign_id: str,
        *,
        settings: Mapping[str, Any],
        options: RequestOptions | None = None,
    ) -> None:
        """Replace a campaign's outreach-settings overrides.

        Args:
            campaign_id: The campaign to configure.
            settings: The overrides tree, shaped like the organization
                settings returned by ``client.outreach.settings()``.
        """
        return await self._patch(
            f"/campaigns/{campaign_id}/advanced",
            cast_to=type(None),
            body={"settings": dict(settings)},
            options=options,
        )

    # -- sequence steps ------------------------------------------------------
    def list_steps(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[CampaignStep]:
        """List a campaign's sequence steps, in order."""
        return self._get_api_list(
            f"/campaigns/{campaign_id}/steps", model=CampaignStep, options=options
        )

    async def create_step(
        self,
        campaign_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        body_sync: NotGivenOr[bool] = NOT_GIVEN,
        body_code: NotGivenOr[bool] = NOT_GIVEN,
        thread_reply: NotGivenOr[bool] = NOT_GIVEN,
        wait_after: NotGivenOr[int] = NOT_GIVEN,
        kind: NotGivenOr[str] = NOT_GIVEN,
        action: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        conditions: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignStep:
        """Add a step to a campaign's sequence, detached from the others.

        Takes the same fields as :meth:`update_step`, applied to the new step,
        so a step can be created with its copy in one call; with none, the
        step is created blank. A body the update refuses creates nothing. Use
        :meth:`append_step` to connect the new step to the end of a linear
        sequence. Requires the ``WRITE_CAMPAIGNS`` permission.
        """
        body = _step_body(
            name=name,
            subject=subject,
            body_html=body_html,
            body_plain=body_plain,
            body_sync=body_sync,
            body_code=body_code,
            thread_reply=thread_reply,
            wait_after=wait_after,
            kind=kind,
            action=action,
            conditions=conditions,
        )
        return await self._post(
            f"/campaigns/{campaign_id}/steps",
            cast_to=CampaignStep,
            body=body or None,
            options=options,
        )

    async def append_step(
        self,
        campaign_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        body_sync: NotGivenOr[bool] = NOT_GIVEN,
        body_code: NotGivenOr[bool] = NOT_GIVEN,
        thread_reply: NotGivenOr[bool] = NOT_GIVEN,
        wait_after: NotGivenOr[int] = NOT_GIVEN,
        kind: NotGivenOr[str] = NOT_GIVEN,
        action: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        conditions: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignStep:
        """Add a step to the end of a linear sequence and connect it.

        Creating the step and connecting the previous one happen together.
        The first step needs no predecessor. An active campaign, an explicit
        stop, a branch or disconnected steps answer ``409`` without creating
        anything: pause an active campaign first, and for a branching
        sequence use :meth:`create_step`. Takes the same fields as
        :meth:`update_step`. Requires the ``WRITE_CAMPAIGNS`` permission.
        """
        body = _step_body(
            name=name,
            subject=subject,
            body_html=body_html,
            body_plain=body_plain,
            body_sync=body_sync,
            body_code=body_code,
            thread_reply=thread_reply,
            wait_after=wait_after,
            kind=kind,
            action=action,
            conditions=conditions,
        )
        return await self._post(
            f"/campaigns/{campaign_id}/steps/append",
            cast_to=CampaignStep,
            body=body or None,
            options=options,
        )

    async def reorder_steps(
        self,
        campaign_id: str,
        *,
        step_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignStep:
        """Put the steps of a linear sequence in a new order.

        Each position keeps its wait, so the order changes which step is sent
        at each point, not when. Only while the campaign is not running and
        has not sent a step yet. Name every step once; the same request
        again gives the same result. Answers the step now first. Requires the
        ``WRITE_CAMPAIGNS`` permission.

        Args:
            campaign_id: The campaign.
            step_ids: Every step of the campaign, in the new order.
        """
        return await self._patch(
            f"/campaigns/{campaign_id}/steps/reorder",
            cast_to=CampaignStep,
            body={"step_ids": list(step_ids)},
            options=options,
        )

    async def update_step(
        self,
        campaign_id: str,
        step_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        body_sync: NotGivenOr[bool] = NOT_GIVEN,
        body_code: NotGivenOr[bool] = NOT_GIVEN,
        thread_reply: NotGivenOr[bool] = NOT_GIVEN,
        wait_after: NotGivenOr[int] = NOT_GIVEN,
        kind: NotGivenOr[str] = NOT_GIVEN,
        action: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        conditions: NotGivenOr[Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignStep:
        """Update a sequence step.

        Args:
            thread_reply: Send the step as a reply in the contact's existing
                conversation (the default for a step written as a follow-up).
            wait_after: Days to wait before the next step fires.
            kind: The step kind; non-email kinds carry their behaviour in
                *action*.
            action: The action configuration for a non-email step.
            conditions: Branch conditions gating the step.
        """
        return await self._patch(
            f"/campaigns/{campaign_id}/steps/{step_id}",
            cast_to=CampaignStep,
            body=_step_body(
                name=name,
                subject=subject,
                body_html=body_html,
                body_plain=body_plain,
                body_sync=body_sync,
                body_code=body_code,
                thread_reply=thread_reply,
                wait_after=wait_after,
                kind=kind,
                action=action,
                conditions=conditions,
            ),
            options=options,
        )

    async def delete_step(
        self,
        campaign_id: str,
        step_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> CampaignStepDeleted:
        """Delete a sequence step."""
        return await self._delete(
            f"/campaigns/{campaign_id}/steps/{step_id}",
            cast_to=CampaignStepDeleted,
            options=options,
        )

    async def set_step_layout(
        self,
        campaign_id: str,
        *,
        positions: Sequence[Mapping[str, Any]],
        options: RequestOptions | None = None,
    ) -> LayoutSaved:
        """Persist the sequence builder's node positions.

        Cosmetic and unaudited.

        Args:
            positions: One ``{"id", "x", "y"}`` entry per step.
        """
        return await self._patch(
            f"/campaigns/{campaign_id}/step-layout",
            cast_to=LayoutSaved,
            body={"positions": [dict(p) for p in positions]},
            options=options,
        )

    # -- A/B variants --------------------------------------------------------
    def list_ab_variants(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[CampaignABVariant]:
        """List a campaign's A/B variants."""
        return self._get_api_list(
            f"/campaigns/{campaign_id}/ab-variants",
            model=CampaignABVariant,
            options=options,
        )

    async def create_ab_variant(
        self,
        campaign_id: str,
        *,
        name: str,
        step_id: NotGivenOr[str] = NOT_GIVEN,
        weight: NotGivenOr[int] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        is_control: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignABVariant:
        """Create an A/B variant.

        Args:
            name: A label for the variant.
            step_id: Scope the variant to one sequence step.
            weight: The variant's share of the split.
            is_control: Mark this variant as the control.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/ab-variants",
            cast_to=CampaignABVariant,
            body=_variant_body(
                name=name,
                step_id=step_id,
                weight=weight,
                subject=subject,
                body_html=body_html,
                body_plain=body_plain,
                is_control=is_control,
                is_active=NOT_GIVEN,
            ),
            options=options,
        )

    async def update_ab_variant(
        self,
        campaign_id: str,
        variant_id: str,
        *,
        name: NotGivenOr[str] = NOT_GIVEN,
        weight: NotGivenOr[int] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        is_control: NotGivenOr[bool] = NOT_GIVEN,
        is_active: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignABVariant:
        """Update an A/B variant."""
        return await self._patch(
            f"/campaigns/{campaign_id}/ab-variants/{variant_id}",
            cast_to=CampaignABVariant,
            body=_variant_body(
                name=name,
                step_id=NOT_GIVEN,
                weight=weight,
                subject=subject,
                body_html=body_html,
                body_plain=body_plain,
                is_control=is_control,
                is_active=is_active,
            ),
            options=options,
        )

    async def delete_ab_variant(
        self,
        campaign_id: str,
        variant_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> CampaignABVariantDeleted:
        """Delete an A/B variant."""
        return await self._delete(
            f"/campaigns/{campaign_id}/ab-variants/{variant_id}",
            cast_to=CampaignABVariantDeleted,
            options=options,
        )

    async def ab_analysis(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignABAnalysis:
        """Retrieve the A/B performance analysis for a campaign."""
        return await self._get(
            f"/campaigns/{campaign_id}/ab-analysis",
            cast_to=CampaignABAnalysis,
            options=options,
        )

    # -- attachments ---------------------------------------------------------
    def list_attachments(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[CampaignAttachment]:
        """List a campaign's attachments, with fresh presigned URLs."""
        return self._get_api_list(
            f"/campaigns/{campaign_id}/attachments",
            model=CampaignAttachment,
            options=options,
        )

    async def upload_attachment(
        self,
        campaign_id: str,
        *,
        file: bytes,
        filename: str,
        content_type: str = "application/octet-stream",
        step_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignAttachment:
        """Upload a file attachment (multipart, max 15 MB).

        Args:
            campaign_id: The campaign to attach to.
            file: The raw file bytes.
            filename: The filename recipients see.
            content_type: The file's MIME type.
            step_id: Scope the attachment to one sequence step instead of the
                whole campaign.
        """
        form = drop_not_given({"step_id": step_id})
        return await self._client.request(
            cast_to=CampaignAttachment,
            method="POST",
            path=f"/campaigns/{campaign_id}/attachments",
            form=form or None,
            files={"file": (filename, file, content_type)},
            options=options,
        )

    async def delete_attachment(
        self,
        campaign_id: str,
        attachment_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> CampaignAttachmentDeleted:
        """Delete an attachment."""
        return await self._delete(
            f"/campaigns/{campaign_id}/attachments/{attachment_id}",
            cast_to=CampaignAttachmentDeleted,
            options=options,
        )

    # -- senders + tracking domain ------------------------------------------
    async def senders(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignSenders:
        """Retrieve a campaign's explicit sender pool."""
        return await self._get(
            f"/campaigns/{campaign_id}/senders",
            cast_to=CampaignSenders,
            options=options,
        )

    async def set_senders(
        self,
        campaign_id: str,
        *,
        senders: Sequence[Mapping[str, Any]],
        options: RequestOptions | None = None,
    ) -> CampaignSenders:
        """Replace a campaign's sender pool wholesale.

        Args:
            senders: One ``{"email_account_id", "weight", "enabled"}`` entry
                per mailbox. This is the desired final set, so a ``PUT`` retry
                is safe.
        """
        return await self._put(
            f"/campaigns/{campaign_id}/senders",
            cast_to=CampaignSenders,
            body={"senders": [dict(s) for s in senders]},
            options=options,
        )

    # -- linked segments + forms --------------------------------------------
    async def list_segments(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignSegments:
        """List the segments linked to a campaign, with live counts."""
        return await self._get(
            f"/campaigns/{campaign_id}/segments",
            cast_to=CampaignSegments,
            options=options,
        )

    async def set_segments(
        self,
        campaign_id: str,
        *,
        segment_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        initial_segment_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignSegments:
        """Replace a campaign's linked segments.

        A linked segment is a live audience source: its members are enrolled as
        leads immediately and kept current as the segment changes. This is the
        desired final set, so a retry is safe; pass ``[]`` to detach every
        segment.

        Args:
            campaign_id: The campaign id.
            segment_ids: The segments to link, at most 20.
            initial_segment_ids: Sent instead of *segment_ids*. Links these
                only while the campaign is still a draft with no linked
                segments, and otherwise answers ``409``
                ``campaign_segments_not_initial`` and changes nothing.
        """
        return await self._put(
            f"/campaigns/{campaign_id}/segments",
            cast_to=CampaignSegments,
            body=drop_not_given(
                {"segment_ids": segment_ids, "initial_segment_ids": initial_segment_ids}
            ),
            options=options,
        )

    async def social_accounts(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignSocialAccounts:
        """List the social accounts that run a campaign's social steps.

        Requires the ``READ_CAMPAIGNS`` API permission.
        """
        return await self._get(
            f"/campaigns/{campaign_id}/social-accounts",
            cast_to=CampaignSocialAccounts,
            options=options,
        )

    async def set_social_accounts(
        self,
        campaign_id: str,
        *,
        account_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignSocialAccounts:
        """Replace the social accounts that run a campaign's social steps.

        This is the desired final set, so a retry is safe; pass ``[]`` to
        remove every social account. A campaign with social steps on a channel
        none of these accounts is on cannot start (``social_accounts_required``).

        Requires the ``WRITE_CAMPAIGNS`` and ``MANAGE_SOCIAL`` API permissions.

        Args:
            campaign_id: The campaign id.
            account_ids: Social account ids from ``client.social.list_accounts``.
        """
        return await self._put(
            f"/campaigns/{campaign_id}/social-accounts",
            cast_to=CampaignSocialAccounts,
            body={"account_ids": list(account_ids)},
            options=options,
        )

    async def list_forms(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignForms:
        """Report how the forms linked from a campaign performed for it."""
        return await self._get(
            f"/campaigns/{campaign_id}/forms",
            cast_to=CampaignForms,
            options=options,
        )

    async def verify_tracking_domain(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignTrackingDomainStatus:
        """Re-check the DNS for a campaign's custom tracking domain."""
        return await self._post(
            f"/campaigns/{campaign_id}/tracking-domain/verify",
            cast_to=CampaignTrackingDomainStatus,
            options=options,
        )

    # -- run lifecycle -------------------------------------------------------
    async def preflight(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignPreflight:
        """Run the pre-launch readiness checks without sending anything."""
        return await self._post(
            f"/campaigns/{campaign_id}/preflight",
            cast_to=CampaignPreflight,
            options=options,
        )

    async def send_test_email(
        self,
        campaign_id: str,
        *,
        account_id: str,
        recipient: str,
        step_id: NotGivenOr[str] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        expected_attachment_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignTestEmail:
        """Send one real preview email for a campaign step.

        Args:
            campaign_id: The campaign to preview.
            account_id: The mailbox to send from.
            recipient: Where to send the preview.
            step_id: Which step to render; defaults to the first.
            contact_id: Render for this contact instead of a sample. Needs the
                ``READ_CONTACTS`` permission as well.
            expected_attachment_ids: The attachments you reviewed for the step
                (``[]`` for none). The test is refused with ``409``
                ``test_attachments_changed`` unless the step sends exactly
                these. An older server ignores it.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/test-email",
            cast_to=CampaignTestEmail,
            body=drop_not_given(
                {
                    "account_id": account_id,
                    "recipient": recipient,
                    "step_id": step_id,
                    "contact_id": contact_id,
                    "expected_attachment_ids": expected_attachment_ids,
                }
            ),
            options=options,
        )

    async def start(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignRunState:
        """Start sending. This dispatches real mail."""
        return await self._post(
            f"/campaigns/{campaign_id}/start",
            cast_to=CampaignRunState,
            options=options,
        )

    async def stop(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignRunState:
        """Stop sending.

        Requires the ``SEND_CAMPAIGNS`` or the ``WRITE_CAMPAIGNS`` permission.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/stop",
            cast_to=CampaignRunState,
            options=options,
        )

    async def bulk_start(
        self,
        *,
        campaign_ids: Sequence[str],
        acknowledge_list_risk: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Start up to 100 campaigns. This dispatches real mail.

        Each campaign goes through the single :meth:`start` path, and one
        failing does not stop the others: read ``failed`` and the per-row
        ``code``. Requires the ``SEND_CAMPAIGNS`` and ``BULK_CAMPAIGNS``
        permissions.

        Args:
            campaign_ids: The campaigns, 1 to 100.
            acknowledge_list_risk: Applied to every campaign, as on a single
                start.
        """
        return await self._post(
            "/campaigns/bulk/start",
            cast_to=BulkMailboxResponse,
            body=drop_not_given(
                {
                    "campaign_ids": list(campaign_ids),
                    "acknowledge_list_risk": acknowledge_list_risk,
                }
            ),
            options=options,
        )

    async def bulk_stop(
        self,
        *,
        campaign_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Stop up to 100 campaigns, with a result per campaign.

        Stopping sets a state, so a retry converges. Requires the
        ``BULK_CAMPAIGNS`` permission with ``SEND_CAMPAIGNS`` or
        ``WRITE_CAMPAIGNS``.
        """
        return await self._post(
            "/campaigns/bulk/stop",
            cast_to=BulkMailboxResponse,
            body={"campaign_ids": list(campaign_ids)},
            options=options,
        )

    async def bulk_delete(
        self,
        *,
        campaign_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Delete up to 100 campaigns, with a result per campaign.

        A retry without the same idempotency key answers ``not_found`` for
        campaigns the first attempt removed. Requires the
        ``WRITE_CAMPAIGNS`` and ``BULK_CAMPAIGNS`` permissions.
        """
        return await self._post(
            "/campaigns/bulk/delete",
            cast_to=BulkMailboxResponse,
            body={"campaign_ids": list(campaign_ids)},
            options=options,
        )

    def logs(
        self,
        campaign_id: str,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[CampaignLog]:
        """List a campaign's activity log (auto-paginating).

        Args:
            limit: Page size (1-100; the server defaults to 50).
        """
        return self._get_api_list(
            f"/campaigns/{campaign_id}/logs",
            model=CampaignLog,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    async def lead_cc(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> CampaignLeadCCList:
        """List the contacts copied on every email to one lead.

        Requires the ``read_campaigns`` and ``read_contacts`` scopes.
        """
        return await self._get(
            f"/campaigns/{campaign_id}/leads/{contact_id}/cc",
            cast_to=CampaignLeadCCList,
            options=options,
        )

    async def set_lead_cc(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        contact_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignLeadCCList:
        """Replace the contacts copied on one lead.

        The body is the whole list, so a retry lands on the same state. An
        empty list removes them all. Requires the ``write_campaigns`` and
        ``read_contacts`` scopes.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            contact_ids: The contacts to copy on every email to the lead.
        """
        return await self._put(
            f"/campaigns/{campaign_id}/leads/{contact_id}/cc",
            cast_to=CampaignLeadCCList,
            body={"contact_ids": list(contact_ids)},
            options=options,
        )

    def lead_cc_suggestions(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[CampaignLeadCCSuggestion]:
        """Offer the lead's likely colleagues to copy.

        Requires the ``read_campaigns`` and ``read_contacts`` scopes. The list
        is not paginated; it is returned as a single page.
        """
        return self._get_api_list(
            f"/campaigns/{campaign_id}/leads/{contact_id}/cc/suggestions",
            model=CampaignLeadCCSuggestion,
            options=options,
        )

    async def lead_hold(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        effective: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignLeadHold:
        """Read whether one lead's flow is currently held.

        Requires the ``read_campaigns`` scope.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            effective: ``True`` answers the hold routing enforces: a send
                waiting for its outcome first (``send_recovery``), then
                review, then the ordinary hold.
        """
        return await self._get(
            f"/campaigns/{campaign_id}/leads/{contact_id}/hold",
            cast_to=CampaignLeadHold,
            query={"effective": effective},
            options=options,
        )

    async def pause_lead(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        until: NotGivenOr[str] = NOT_GIVEN,
        reason: NotGivenOr[str] = NOT_GIVEN,
        only_if_unheld: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignLeadHold:
        """Park one contact's flow inside one campaign.

        The contact stays subscribed and stays a lead of the campaign; this is
        not an unsubscribe or a suppression. The request states an absolute
        hold, so a retry lands on the same row. Requires the
        ``write_campaigns`` scope.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            until: RFC 3339 time the hold lifts. Omit it to hold with no end,
                which only :meth:`resume_lead` lifts.
            reason: A note on why the lead is held.
            only_if_unheld: Refuse with ``409`` ``lead_already_held`` instead of
                replacing a hold the lead already has. An older server ignores
                it and replaces the hold.
        """
        body = drop_not_given(
            {"until": until, "reason": reason, "only_if_unheld": only_if_unheld}
        )
        return await self._post(
            f"/campaigns/{campaign_id}/leads/{contact_id}/pause",
            cast_to=CampaignLeadHold,
            body=body or None,
            options=options,
        )

    async def resume_lead(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        expected_hold: NotGivenOr[LeadHold | Mapping[str, Any]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignLeadHold:
        """Lift a lead's hold now.

        Resuming a lead that is not held succeeds. Requires the
        ``write_campaigns`` scope.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            expected_hold: The hold you reviewed, as :meth:`lead_hold` answered
                it. Only that exact hold is lifted; a different one answers
                ``409`` ``lead_hold_changed``, and a lead waiting for review
                or for a send to be confirmed ``lead_hold_not_resumable``. An
                older server ignores it and lifts any ordinary hold.
        """
        body = (
            None
            if isinstance(expected_hold, NotGiven)
            else {"expected_hold": _hold_body(expected_hold)}
        )
        return await self._post(
            f"/campaigns/{campaign_id}/leads/{contact_id}/resume",
            cast_to=CampaignLeadHold,
            body=body,
            options=options,
        )

    async def bulk_pause_leads(
        self,
        campaign_id: str,
        *,
        contact_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        expected_holds: NotGivenOr[
            Sequence[CampaignLeadHoldRead | Mapping[str, Any]]
        ] = NOT_GIVEN,
        until: NotGivenOr[str | None] = NOT_GIVEN,
        reason: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Hold up to 500 leads of one campaign, with a result per lead.

        Each lead goes through :meth:`pause_lead`; a contact that is not a
        lead of the campaign answers ``not_found`` in its row. The hold is
        absolute, so a retry lands on the same rows. Requires the
        ``WRITE_CAMPAIGNS`` and ``BULK_CAMPAIGNS`` permissions.

        Args:
            campaign_id: The campaign.
            contact_ids: The leads, 1 to 500. Leave it out when sending
                *expected_holds*, which names the leads itself.
            expected_holds: The holds you reviewed: the ``results`` of
                :meth:`bulk_lead_holds`, or ``{"contact_id", "hold"}`` rows
                with ``None`` for a lead that had none. Each lead is written
                only while its hold is still that one; otherwise its row
                answers ``lead_already_held``, ``lead_hold_changed`` or
                ``lead_hold_not_resumable``. Send it without *contact_ids*, so
                a server that predates it refuses the call instead of writing
                unguarded.
            until: RFC 3339 time the holds lift, or ``None`` for no end.
            reason: A note shown next to each hold.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/leads/bulk/pause",
            cast_to=BulkMailboxResponse,
            body=_bulk_hold_body(
                contact_ids=contact_ids,
                expected_holds=expected_holds,
                until=until,
                reason=reason,
            ),
            options=options,
        )

    async def bulk_resume_leads(
        self,
        campaign_id: str,
        *,
        contact_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        expected_holds: NotGivenOr[
            Sequence[CampaignLeadHoldRead | Mapping[str, Any]]
        ] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> BulkMailboxResponse:
        """Lift the hold on up to 500 leads of one campaign.

        Requires the ``WRITE_CAMPAIGNS`` and ``BULK_CAMPAIGNS`` permissions.

        Args:
            campaign_id: The campaign.
            contact_ids: The leads, 1 to 500. Leave it out when sending
                *expected_holds*, which names the leads itself.
            expected_holds: The holds you reviewed: the ``results`` of
                :meth:`bulk_lead_holds`, or ``{"contact_id", "hold"}`` rows
                with ``None`` for a lead that had none. Each lead is written
                only while its hold is still that one; otherwise its row
                answers ``lead_already_held``, ``lead_hold_changed`` or
                ``lead_hold_not_resumable``. Send it without *contact_ids*, so
                a server that predates it refuses the call instead of writing
                unguarded.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/leads/bulk/resume",
            cast_to=BulkMailboxResponse,
            body=_bulk_hold_body(
                contact_ids=contact_ids, expected_holds=expected_holds
            ),
            options=options,
        )

    async def bulk_lead_holds(
        self,
        campaign_id: str,
        *,
        contact_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignLeadHolds:
        """Read the effective hold of up to 500 leads at once. Writes nothing.

        Pass the ``results`` to :meth:`bulk_pause_leads` or
        :meth:`bulk_resume_leads` as *expected_holds* to change only leads
        whose hold is still the one you read. Requires the
        ``READ_CAMPAIGNS`` permission.

        Args:
            campaign_id: The campaign.
            contact_ids: The contacts, 1 to 500. Repeats are read once.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/leads/bulk/holds",
            cast_to=CampaignLeadHolds,
            body={"contact_ids": list(contact_ids)},
            options=options,
        )

    async def record_external_reply(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        source: str,
        note: NotGivenOr[str] = NOT_GIVEN,
        stop_scope: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ExternalRepliesChanged:
        """Record that a lead replied somewhere Warmbly cannot see.

        A lead has at most one current external reply per campaign, so
        repeating the call changes nothing (``changed`` is ``0``). Requires
        the ``WRITE_CAMPAIGNS`` permission.

        Args:
            campaign_id: The campaign that gets the credit.
            contact_id: The lead.
            source: Where they replied: ``email``, ``phone``, ``sms``,
                ``linkedin``, ``whatsapp``, ``in_person`` or ``other``.
            note: A note for the contact's timeline, up to 500 characters.
            stop_scope: ``campaign`` (the default) pauses the lead here,
                ``all_active`` also in every other active campaign, and
                ``none`` leaves sending alone.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/leads/{contact_id}/external-reply",
            cast_to=ExternalRepliesChanged,
            body=_external_reply_body(source=source, note=note, stop_scope=stop_scope),
            options=options,
        )

    async def bulk_record_external_replies(
        self,
        campaign_id: str,
        *,
        contact_ids: Sequence[str],
        source: str,
        note: NotGivenOr[str] = NOT_GIVEN,
        stop_scope: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ExternalRepliesChanged:
        """Record an external reply for up to 500 leads of one campaign.

        Leads already marked are skipped, and one contact that is not a lead
        of the campaign fails the whole request. Requires the
        ``WRITE_CAMPAIGNS`` and ``BULK_CAMPAIGNS`` permissions.

        Args:
            campaign_id: The campaign that gets the credit.
            contact_ids: The leads, 1 to 500.
            source: As on :meth:`record_external_reply`.
            note: As on :meth:`record_external_reply`.
            stop_scope: As on :meth:`record_external_reply`.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/leads/bulk/external-reply",
            cast_to=ExternalRepliesChanged,
            body=_external_reply_body(
                source=source,
                note=note,
                stop_scope=stop_scope,
                contact_ids=contact_ids,
            ),
            options=options,
        )

    async def undo_external_reply(
        self,
        campaign_id: str,
        contact_id: str,
        reply_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> ExternalRepliesChanged:
        """Undo a recorded external reply and lift only the pauses it made.

        Repeating it changes nothing. Requires the ``WRITE_CAMPAIGNS``
        permission.

        Args:
            campaign_id: The campaign.
            contact_id: The lead.
            reply_id: The reply's id: ``external_reply.id`` on a row of
                ``client.contacts.list_campaigns(contact_id)``.
        """
        return await self._delete(
            f"/campaigns/{campaign_id}/leads/{contact_id}/external-reply/{reply_id}",
            cast_to=ExternalRepliesChanged,
            options=options,
        )

    async def placement_monitor(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> PlacementMonitorEnvelope:
        """Get the campaign's scheduled placement test.

        ``data`` is ``None`` when the campaign has none. Requires the
        ``read_campaigns`` scope.
        """
        return await self._get(
            f"/campaigns/{campaign_id}/placement-monitor",
            cast_to=PlacementMonitorEnvelope,
            options=options,
        )

    async def put_placement_monitor(
        self,
        campaign_id: str,
        *,
        enabled: NotGivenOr[bool] = NOT_GIVEN,
        interval_days: NotGivenOr[int] = NOT_GIVEN,
        panel: NotGivenOr[str] = NOT_GIVEN,
        alert_below: NotGivenOr[int] = NOT_GIVEN,
        pause_on_alert: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> PlacementMonitorEnvelope:
        """Create or update the campaign's scheduled placement test.

        A field left out keeps its stored value, or the default on a new
        monitor. Putting the same body twice lands on the same state. Requires
        the ``send_campaigns`` scope.

        Args:
            campaign_id: The campaign.
            enabled: Whether the monitor runs.
            interval_days: Days between tests, 1 to 30 (default 7).
            panel: ``instance`` (default), ``workspace`` or ``cloud``.
            alert_below: Alert when the inbox rate falls below this percent,
                0 to 100 (default 70).
            pause_on_alert: Pause the campaign when the alert fires.
        """
        return await self._put(
            f"/campaigns/{campaign_id}/placement-monitor",
            cast_to=PlacementMonitorEnvelope,
            body=_monitor_body(
                enabled=enabled,
                interval_days=interval_days,
                panel=panel,
                alert_below=alert_below,
                pause_on_alert=pause_on_alert,
            ),
            options=options,
        )

    async def delete_placement_monitor(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> PlacementMonitorDeleted:
        """Remove the campaign's scheduled placement test.

        Requires the ``send_campaigns`` scope.
        """
        return await self._delete(
            f"/campaigns/{campaign_id}/placement-monitor",
            cast_to=PlacementMonitorDeleted,
            options=options,
        )

    async def sender_capacity(
        self,
        *,
        account_id: NotGivenOr[str] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        priority: NotGivenOr[str] = NOT_GIVEN,
        allocation_mode: NotGivenOr[str] = NOT_GIVEN,
        allocation_weight: NotGivenOr[int] = NOT_GIVEN,
        reserved_slots: NotGivenOr[int] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SenderCapacity:
        """See how mailboxes' daily capacity is shared between campaigns.

        Pass *account_id* for one mailbox, *campaign_id* for a campaign's
        pool, or both for one mailbox of that pool. With *campaign_id* the
        campaign is assumed to be active, and the sharing settings preview a
        change without saving it; save it with :meth:`update`. Requires the
        ``READ_CAMPAIGNS`` permission.

        Args:
            account_id: The mailbox.
            campaign_id: The campaign.
            priority: Preview this priority, as on :meth:`create`.
            allocation_mode: Preview this mode, as on :meth:`create`.
            allocation_weight: Preview this weight, as on :meth:`create`.
            reserved_slots: Preview this reservation, as on :meth:`create`.
        """
        return await self._get(
            "/campaigns/sender-capacity",
            cast_to=SenderCapacity,
            query={
                "account_id": account_id,
                "campaign_id": campaign_id,
                "priority": priority,
                "allocation_mode": allocation_mode,
                "allocation_weight": allocation_weight,
                "reserved_slots": reserved_slots,
            },
            options=options,
        )

    async def send_plan(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignSendPlan:
        """Get today's sending plan: what will go out and every limit that
        decided it.

        Read through the scheduler's own gates, so the plan cannot promise a
        volume the send path would refuse. Requires the ``read_campaigns``
        scope.
        """
        return await self._get(
            f"/campaigns/{campaign_id}/send-plan",
            cast_to=CampaignSendPlan,
            options=options,
        )

    async def warmup_placement(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignWarmupPlacement:
        """Get where each arm of the campaign's opening steps landed when
        warmup carried it over the last 30 days.

        Requires the ``read_campaigns`` scope.
        """
        return await self._get(
            f"/campaigns/{campaign_id}/warmup-placement",
            cast_to=CampaignWarmupPlacement,
            options=options,
        )

    async def review(
        self, campaign_id: str, *, options: RequestOptions | None = None
    ) -> CampaignReviewSummary:
        """Get the campaign's review readiness report.

        Counts leads by review state, lists the fields the emails print that
        unstarted leads have empty, and reports how much of the first email's
        AI copy is written ahead. Requires the ``read_campaigns`` scope.
        """
        return await self._get(
            f"/campaigns/{campaign_id}/review",
            cast_to=CampaignReviewSummary,
            options=options,
        )

    async def set_review(
        self,
        campaign_id: str,
        *,
        enabled: bool,
        options: RequestOptions | None = None,
    ) -> CampaignReviewChange:
        """Turn review mode on or off.

        With review on, each new lead is held until a member approves it, so
        nothing goes out to it before then. Turning it on holds the leads not
        yet emailed; turning it off approves every waiting lead, which puts
        mail in motion. The request states an absolute mode, so a retry
        changes nothing more.

        Requires the ``write_campaigns`` scope, and ``send_campaigns`` as well
        to turn review off.
        """
        return await self._put(
            f"/campaigns/{campaign_id}/review",
            cast_to=CampaignReviewChange,
            body={"enabled": enabled},
            options=options,
        )

    def list_review_leads(
        self,
        campaign_id: str,
        *,
        status: NotGivenOr[str] = NOT_GIVEN,
        missing: NotGivenOr[str] = NOT_GIVEN,
        q: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[CampaignReviewLead]:
        """List the campaign's leads with their review state (auto-paginating).

        Ordered by email address. Requires the ``read_campaigns`` and
        ``read_contacts`` scopes.

        Args:
            status: ``all`` (the default), ``waiting``, ``ready``, ``held`` or
                ``started``.
            missing: Keep leads with this field empty: ``FirstName``,
                ``LastName``, ``Company`` or ``Phone``.
            q: Search the lead's email, name and company.
            limit: Page size.
        """
        return self._get_api_list(
            f"/campaigns/{campaign_id}/review/leads",
            model=CampaignReviewLead,
            query={
                "status": status,
                "missing": missing,
                "q": q,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    async def approve_review_leads(
        self,
        campaign_id: str,
        *,
        contact_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        select_all: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignReviewChange:
        """Approve waiting leads so their first email can go out.

        Approving a lead that is not waiting changes nothing, so a retry of a
        ``contact_ids`` call is safe. With ``select_all=True`` a fresh call
        also approves leads that started waiting since the first one; the
        SDK's own retries reuse one idempotency key, and to retry by hand
        pass the same ``options={"idempotency_key": ...}`` both times. A
        ``409`` ``idempotency_outcome_unknown`` means the first attempt may
        already have approved leads and the same key only repeats that
        answer. The counts in :meth:`review` cannot say which leads those
        were, so reconcile the ``contact_ids`` you sent with
        :meth:`list_review_leads` and approve only the ones still waiting. A
        fresh ``select_all`` call is a new approval of whoever is waiting now
        (see the retries guide).
        Requires the ``send_campaigns`` scope.

        Args:
            contact_ids: The leads to approve.
            select_all: Approve every waiting lead instead (sent as ``all``).
        """
        body = drop_not_given(
            {
                "contact_ids": (
                    NOT_GIVEN
                    if isinstance(contact_ids, NotGiven)
                    else list(contact_ids)
                ),
                "all": select_all,
            }
        )
        return await self._post(
            f"/campaigns/{campaign_id}/review/approve",
            cast_to=CampaignReviewChange,
            body=body,
            options=options,
        )

    async def reopen_review_leads(
        self,
        campaign_id: str,
        *,
        contact_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> CampaignReviewChange:
        """Put leads not yet emailed back into review.

        Reopening a lead that is already waiting changes nothing, so a retry
        is safe. To hold every lead, turn review on with :meth:`set_review`.
        Requires the ``write_campaigns`` scope.
        """
        return await self._post(
            f"/campaigns/{campaign_id}/review/reopen",
            cast_to=CampaignReviewChange,
            body={"contact_ids": list(contact_ids)},
            options=options,
        )

    async def write_review_ai(
        self,
        campaign_id: str,
        *,
        step_id: NotGivenOr[str] = NOT_GIVEN,
        contact_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        waiting_only: NotGivenOr[bool] = NOT_GIVEN,
        after: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> CampaignReviewWriteResult:
        """Write AI copy ahead for one pass of leads still missing it.

        Each pass skips what is already written, so a retry charges nothing
        twice. Call it again with the returned ``next`` as ``after`` while
        ``remaining`` is above zero. AI usage is charged to the workspace
        balance; a pass that runs out stops early and names why in
        ``stopped``.

        Requires the ``write_campaigns`` scope, and the member's ``use_ai``.

        Args:
            step_id: The email step to write (the first email when omitted).
            contact_ids: Only these leads. Omit it to write every lead; an
                empty list is refused.
            waiting_only: Only leads waiting for review.
            after: The previous pass's ``next`` cursor.
        """
        body = drop_not_given(
            {
                "step_id": step_id,
                "contact_ids": (
                    NOT_GIVEN
                    if isinstance(contact_ids, NotGiven)
                    else list(contact_ids)
                ),
                "waiting_only": waiting_only,
                "after": after,
            }
        )
        return await self._post(
            f"/campaigns/{campaign_id}/review/write",
            cast_to=CampaignReviewWriteResult,
            body=body,
            options=options,
        )

    async def lead_emails(
        self,
        campaign_id: str,
        contact_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> LeadEmails:
        """Render every email step for one lead, as it will be sent.

        Requires the ``read_campaigns`` and ``read_contacts`` scopes.
        """
        return await self._get(
            f"/campaigns/{campaign_id}/leads/{contact_id}/emails",
            cast_to=LeadEmails,
            options=options,
        )

    async def personalize_lead_email(
        self,
        campaign_id: str,
        contact_id: str,
        step_id: str,
        *,
        subject: str,
        body_html: str,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> LeadStepOverride:
        """Store this lead's own copy of one email step.

        It replaces the step's copy for this lead only, as a whole, so a retry
        lands on the same row. A step already sent to the lead is refused with
        ``lead_step_sent``. Requires the ``write_campaigns`` and
        ``read_contacts`` scopes.

        Args:
            subject: The subject (ignored for a threaded follow-up).
            body_html: The HTML body. Merge tags and AI blocks still render.
            body_plain: The plain-text body.
        """
        return await self._put(
            f"/campaigns/{campaign_id}/leads/{contact_id}/emails/{step_id}",
            cast_to=LeadStepOverride,
            body=drop_not_given(
                {"subject": subject, "body_html": body_html, "body_plain": body_plain}
            ),
            options=options,
        )

    async def reset_lead_email(
        self,
        campaign_id: str,
        contact_id: str,
        step_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> None:
        """Drop this lead's own copy, so the step's copy goes out again.

        Resetting a copy that is not there succeeds. Requires the
        ``write_campaigns`` and ``read_contacts`` scopes.
        """
        return await self._delete(
            f"/campaigns/{campaign_id}/leads/{contact_id}/emails/{step_id}",
            cast_to=type(None),
            options=options,
        )

    async def write_lead_email_ai(
        self,
        campaign_id: str,
        contact_id: str,
        step_id: str,
        *,
        rewrite: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> LeadEmails:
        """Write one lead's AI copy for one step now, and return their emails.

        The copy is kept where the send reads it, so a retry writes and
        charges nothing more. ``rewrite=True`` replaces copy already written
        and is charged again. Requires the ``write_campaigns`` and
        ``read_contacts`` scopes, and the member's ``use_ai``.
        """
        body = drop_not_given({"rewrite": rewrite})
        return await self._post(
            f"/campaigns/{campaign_id}/leads/{contact_id}/emails/{step_id}/write",
            cast_to=LeadEmails,
            body=body or None,
            options=options,
        )
