"""The ``unibox`` resource: the organization-wide unified inbox.

Maps to the ``/v1/unibox`` route group. The unibox is message-centric rather
than thread-centric: :meth:`Unibox.list` returns one preview row per
conversation, :meth:`Unibox.retrieve` opens a single message by id, and
:meth:`Unibox.thread` expands the full conversation. On top of that sit the
write paths (reply, compose, mark-seen, labels, snoozes, scheduled sends),
autosaved compose drafts, and the inbox agent's pending drafts.

The AI draft endpoints (:meth:`Unibox.draft_reply`, :meth:`Unibox.draft_compose`)
consume AI credits and never send; an exhausted balance surfaces as
:class:`~warmbly.PaymentRequiredError`.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from pydantic import Field

from .._models import BaseModel
from .._pagination import AsyncPaginator, SyncCursorPage
from .._resource import AsyncAPIResource, SyncAPIResource
from .._types import NOT_GIVEN, NotGivenOr, RequestOptions, is_given
from .._utils import drop_not_given

__all__ = [
    "AgentDraft",
    "AgentDraftDiscarded",
    "AgentDraftUpserted",
    "AsyncUnibox",
    "ComposeCandidates",
    "ComposeDraft",
    "ComposeDraftDeleted",
    "ComposeDraftSaved",
    "ComposeResult",
    "FolderMove",
    "GeneratedDraft",
    "Message",
    "MessagePreview",
    "ReplyHistory",
    "ReplyHistoryMessage",
    "ScheduledSend",
    "ScheduledSendCancelled",
    "SeenResult",
    "SendResult",
    "Snooze",
    "SnoozeDeleted",
    "ThreadLabels",
    "Unibox",
    "UniboxOverview",
    "UnseenCount",
]


class MessagePreview(BaseModel):
    """One row of the inbox list: a message stripped down to its preview.

    ``ai_draft_skip_reason`` can appear on :meth:`Unibox.thread` rows when the
    inbox agent chose not to draft a reply to that message.

    :meth:`Unibox.thread` rows also carry what a reply needs: ``message_id``
    (the RFC ``Message-ID``, for *in_reply_to*), ``cc``, ``reply_to`` and
    ``reply_parent_id``, the stored message this one directly answers.
    ``exclude_from_reply`` marks a draft or a forward filed into the
    conversation, which is not part of its reply chain. ``sent_copy`` says the
    row sits in Sent; it does not prove who wrote it. ``answers_mailbox_id``
    is the sending mailbox when the reply reached a shared reply inbox.
    ``campaign_id`` appears on list rows whose conversation belongs to a
    campaign.
    """

    id: str
    email_id: str | None = None
    thread_id: str | None = None
    from_addr: Sequence[str] = []
    to_addr: Sequence[str] = []
    subject: str | None = None
    snippet: str | None = None
    internal_date: str | None = None
    seen: bool | None = None
    message_count: int | None = None
    has_unread: bool | None = None
    labels: Sequence[dict[str, Any]] = []
    ai_draft_skip_reason: str | None = None
    answers_mailbox_id: str | None = None
    sent_copy: bool | None = None
    message_id: str | None = None
    reply_parent_id: str | None = None
    cc: Sequence[str] = []
    reply_to: Sequence[str] = []
    exclude_from_reply: bool | None = None
    campaign_id: str | None = None


class Message(BaseModel):
    """A full stored message, as returned by :meth:`Unibox.retrieve`.

    Distinct from :class:`MessagePreview`, which is the row shape the list and
    thread endpoints return: this one carries the addresses under their header
    names and the message body. ``body_truncated`` marks a message whose stored
    body could not be read, in which case ``body_plain`` holds only the preview
    snippet — show a notice rather than presenting it as the whole message.
    ``body_html`` is sanitized for display before it leaves the API.
    """

    id: str
    email_id: str | None = None
    folder: str | None = None
    thread_id: str | None = None
    parent_id: str | None = None
    message_id: str | None = None
    gmail_id: str | None = None
    uid: int | None = None
    mod_seq: int | None = None
    flags: Sequence[str] = []
    from_: Sequence[str] = Field(default=[], alias="from")
    to: Sequence[str] = []
    cc: Sequence[str] = []
    bcc: Sequence[str] = []
    reply_to: Sequence[str] = Field(default=[], alias="ReplyTo")
    in_reply_to: Sequence[str] = []
    subject: str | None = None
    size: int | None = None
    date: str | None = None
    internal_date: str | None = None
    body_plain: str | None = None
    body_html: str | None = None
    body_truncated: bool | None = None


class ReplyHistoryMessage(BaseModel):
    """One earlier message a quoted reply can carry."""

    id: str
    from_: str | None = Field(default=None, alias="from")
    date: str | None = None
    body_plain: str | None = None


class ReplyHistory(BaseModel):
    """Earlier messages missing from a message's own quote, nearest parent first.

    ``notice`` is ``limited`` (the list was cut at 11 messages or 48,000
    bytes), ``unlinked`` (a parent could not be matched), ``unavailable`` (a
    stored body could not be read) or ``None``.
    """

    messages: Sequence[ReplyHistoryMessage] = []
    notice: str | None = None


class UnseenCount(BaseModel):
    """The unread count for the organization, or for one mailbox."""

    count: int | None = None


class UniboxOverview(BaseModel):
    """Roll-up counts behind the inbox scope rail and metric strip.

    ``folders`` carries an ``{"folder", "unread", "total"}`` entry per
    canonical folder (``inbox``, ``sent``, ``drafts``, ``archive``, ``spam``,
    ``trash``). ``automated`` and ``automated_unread`` count conversations no
    person wrote in; they are left out of the other counts, so ``unread``,
    ``today``, ``week``, the inbox folder and the mailbox and tag entries do
    not include them. ``drafts`` counts each visible thread once across
    mailbox drafts and pending agent drafts. ``social_unread`` counts social
    conversations with unread messages; it is ``None`` without the social
    add-on or for a credential without ``READ_SOCIAL``.
    """

    total: int | None = None
    unread: int | None = None
    today: int | None = None
    week: int | None = None
    snoozed: int | None = None
    awaiting_reply: int | None = None
    automated: int | None = None
    automated_unread: int | None = None
    awaiting_agent_draft: int | None = None
    drafts: int | None = None
    scheduled_pending: int | None = None
    scheduled_pending_max: int | None = None
    social_unread: int | None = None
    folders: Sequence[dict[str, Any]] = []
    mailboxes: Sequence[dict[str, Any]] = []
    tags: Sequence[dict[str, Any]] = []
    categories: Sequence[dict[str, Any]] = []
    generated_at: str | None = None
    window_today_start: str | None = None
    window_week_start: str | None = None


class ThreadLabels(BaseModel):
    """The conversation labels attached to a thread."""

    data: Sequence[dict[str, Any]] = []


class SeenResult(BaseModel):
    """The echo of a bulk mark-seen request."""

    email_ids: Sequence[str] = []
    seen: bool | None = None


class SendResult(BaseModel):
    """The result of queueing a send (reply, compose, or agent-draft approval).

    A send is always queued as a task, so ``task_id`` identifies the queued
    work and ``scheduled_at`` is when it fires: for ``send_mode="instant"``
    that is effectively now.
    """

    task_id: str | None = None
    scheduled_at: str | None = None
    send_mode: str | None = None


class ComposeResult(SendResult):
    """The result of a compose send, including which mailbox was chosen.

    In ``auto`` mode the server picks the mailbox and explains the choice in
    ``picked_reason``.
    """

    account_id: str | None = None
    account_email: str | None = None
    auto: bool | None = None
    picked_reason: str | None = None


class ComposeCandidates(BaseModel):
    """Scored mailbox candidates for composing to a given recipient.

    ``suppression`` is non-``None`` when the recipient is on the organization's
    suppression list; sending to them will be refused.
    """

    accounts: Sequence[dict[str, Any]] = []
    recommended_account_id: str | None = None
    recommended_reason: str | None = None
    contact: dict[str, Any] | None = None
    suppression: dict[str, Any] | None = None


class GeneratedDraft(BaseModel):
    """An AI-generated draft, plus what it cost.

    Exactly one of ``text`` and ``question`` is set: the model returns a
    clarifying ``question`` when the prompt is too thin to draft from.
    """

    text: str | None = None
    question: str | None = None
    credits_remaining: int | None = None
    credits_charged: int | None = None
    tokens_used: int | None = None
    model: str | None = None
    grounding: dict[str, Any] | None = None


class ComposeDraft(BaseModel):
    """An autosaved compose draft (permissive)."""

    id: str
    email_account_id: str | None = None
    to: Sequence[str] = []
    cc: Sequence[str] = []
    bcc: Sequence[str] = []
    subject: str | None = None
    body: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class ComposeDraftSaved(BaseModel):
    """The id echoed back by an autosave upsert."""

    id: str | None = None


class ComposeDraftDeleted(BaseModel):
    """The result of deleting a compose draft."""

    deleted: bool | None = None


class AgentDraft(BaseModel):
    """A reply drafted by the inbox agent, or written by an API key through
    :meth:`Unibox.upsert_thread_draft`, and held for human review.

    ``source_message_id`` is the inbound message the draft answers and
    ``in_reply_to`` that message's RFC ``Message-ID``, referenced on send.
    ``model`` is the writer: the agent's model, or the ``source`` label an API
    key gave. ``confidence`` is 0 to 1. ``status`` is ``pending``,
    ``approved`` or ``discarded``; the approved send goes out as the mailbox's
    owner (``owner_user_id``). ``automatic_reply`` is ``interested``,
    ``details`` or ``meeting`` when a workspace rule will send the draft by
    itself; discard it while it is pending to stop that.
    """

    id: str
    organization_id: str | None = None
    #: Never sent by the API; the mailbox is ``email_account_id``. Kept so
    #: code that reads it still gets ``None``.
    email_id: str | None = None
    email_account_id: str | None = None
    owner_user_id: str | None = None
    thread_id: str | None = None
    source_message_id: str | None = None
    contact_id: str | None = None
    campaign_id: str | None = None
    to_addr: str | None = None
    subject: str | None = None
    in_reply_to: str | None = None
    body: str | None = None
    intent_class: str | None = None
    automatic_reply: str | None = None
    confidence: float | None = None
    model: str | None = None
    status: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class AgentDraftUpserted(BaseModel):
    """The result of writing a reply draft for a thread.

    ``created`` is ``False`` when an existing pending draft was replaced.
    """

    id: str
    status: str | None = None
    created: bool | None = None


class FolderMove(BaseModel):
    """The filing a :meth:`Unibox.move_folder` call applied."""

    email_ids: Sequence[str] = []
    thread_ids: Sequence[str] = []
    folder: str | None = None


class AgentDraftDiscarded(BaseModel):
    """The result of discarding an agent draft."""

    status: str | None = None


class Snooze(BaseModel):
    """A thread hidden from the inbox until ``snoozed_until``."""

    id: str | None = None
    user_id: str | None = None
    thread_id: str | None = None
    snoozed_until: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class SnoozeDeleted(BaseModel):
    """The result of un-snoozing a thread (``204 No Content``)."""

    thread_id: str | None = None
    deleted: bool | None = None


class ScheduledSend(BaseModel):
    """A queued send awaiting its scheduled time."""

    task_id: str | None = None
    scheduled_at: str | None = None
    created_at: str | None = None
    account_id: str | None = None
    account_email: str | None = None
    account_name: str | None = None
    to: Sequence[str] = []
    cc: Sequence[str] = []
    bcc: Sequence[str] = []
    subject: str | None = None
    snippet: str | None = None
    thread_id: str | None = None


class ScheduledSendCancelled(BaseModel):
    """The result of cancelling a scheduled send (``204 No Content``)."""

    task_id: str | None = None
    cancelled: bool | None = None


def _list_query(
    *,
    limit: NotGivenOr[int],
    cursor: NotGivenOr[str],
    email_ids: NotGivenOr[Sequence[str]],
    folder: NotGivenOr[str],
    direction: NotGivenOr[str],
    from_: NotGivenOr[str],
    address: NotGivenOr[str],
    subject: NotGivenOr[str],
    unseen: NotGivenOr[bool],
    snoozed: NotGivenOr[str],
    awaiting_reply: NotGivenOr[bool],
    agent_drafts: NotGivenOr[bool],
    uncategorized: NotGivenOr[bool],
    category_ids: NotGivenOr[Sequence[str]],
    tag_ids: NotGivenOr[Sequence[str]],
    automated: NotGivenOr[bool],
    include_archived: NotGivenOr[bool],
    campaign_id: NotGivenOr[str],
    contact_id: NotGivenOr[str],
    since: NotGivenOr[str],
    until: NotGivenOr[str],
    sort: NotGivenOr[str] = NOT_GIVEN,
    read_state: NotGivenOr[str] = NOT_GIVEN,
    waiting_on_me: NotGivenOr[bool] = NOT_GIVEN,
) -> dict[str, Any]:
    """Build the ``GET /unibox`` query string.

    The endpoint takes comma-joined id lists and lowercase ``"true"`` for its
    boolean filters, so the joining/stringifying happens here rather than in
    every caller.
    """
    return {
        "limit": limit,
        "cursor": cursor,
        "email_ids": ",".join(email_ids) if is_given(email_ids) else NOT_GIVEN,
        "folder": folder,
        "direction": direction,
        "from": from_,
        "address": address,
        "subject": subject,
        "unseen": "true" if unseen is True else NOT_GIVEN,
        "snoozed": snoozed,
        "awaiting_reply": "true" if awaiting_reply is True else NOT_GIVEN,
        "agent_drafts": "true" if agent_drafts is True else NOT_GIVEN,
        "uncategorized": "true" if uncategorized is True else NOT_GIVEN,
        "category_ids": (
            ",".join(category_ids) if is_given(category_ids) else NOT_GIVEN
        ),
        "tag_ids": ",".join(tag_ids) if is_given(tag_ids) else NOT_GIVEN,
        "automated": (
            ("true" if automated else "false") if is_given(automated) else NOT_GIVEN
        ),
        "include_archived": "true" if include_archived is True else NOT_GIVEN,
        "campaign_id": campaign_id,
        "contact_id": contact_id,
        "since": since,
        "until": until,
        "sort": sort,
        "read_state": read_state,
        "waiting_on_me": (
            ("true" if waiting_on_me else "false")
            if is_given(waiting_on_me)
            else NOT_GIVEN
        ),
    }


def _reply_body(
    *,
    email_account_id: str,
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
    forward_message_id: NotGivenOr[str],
    quote_message_id: NotGivenOr[str],
    quote_history_ids: NotGivenOr[Sequence[str]],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "email_account_id": email_account_id,
            "to": list(to),
            "cc": list(cc) if is_given(cc) else NOT_GIVEN,
            "bcc": list(bcc) if is_given(bcc) else NOT_GIVEN,
            "subject": subject,
            "body_html": body_html,
            "body_plain": body_plain,
            "in_reply_to": list(in_reply_to) if is_given(in_reply_to) else NOT_GIVEN,
            "thread_id": thread_id,
            "send_mode": send_mode,
            "scheduled_at": scheduled_at,
            "forward_message_id": forward_message_id,
            "quote_message_id": quote_message_id,
            "quote_history_ids": (
                list(quote_history_ids) if is_given(quote_history_ids) else NOT_GIVEN
            ),
        }
    )


def _compose_body(
    *,
    to: Sequence[str],
    subject: str,
    email_account_id: NotGivenOr[str],
    from_tag_id: NotGivenOr[str],
    body_html: NotGivenOr[str],
    body_plain: NotGivenOr[str],
    cc: NotGivenOr[Sequence[str]],
    bcc: NotGivenOr[Sequence[str]],
    send_mode: NotGivenOr[str],
    scheduled_at: NotGivenOr[str],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "email_account_id": email_account_id,
            "from_tag_id": from_tag_id,
            "to": list(to),
            "cc": list(cc) if is_given(cc) else NOT_GIVEN,
            "bcc": list(bcc) if is_given(bcc) else NOT_GIVEN,
            "subject": subject,
            "body_html": body_html,
            "body_plain": body_plain,
            "send_mode": send_mode,
            "scheduled_at": scheduled_at,
        }
    )


def _draft_body(
    *,
    email_account_id: NotGivenOr[str],
    to: NotGivenOr[Sequence[str]],
    cc: NotGivenOr[Sequence[str]],
    bcc: NotGivenOr[Sequence[str]],
    subject: NotGivenOr[str],
    body: NotGivenOr[str],
) -> dict[str, Any]:
    return drop_not_given(
        {
            "email_account_id": email_account_id,
            "to": list(to) if is_given(to) else NOT_GIVEN,
            "cc": list(cc) if is_given(cc) else NOT_GIVEN,
            "bcc": list(bcc) if is_given(bcc) else NOT_GIVEN,
            "subject": subject,
            "body": body,
        }
    )


class Unibox(SyncAPIResource):
    """Synchronous ``unibox`` resource."""

    # -- reading ------------------------------------------------------------
    def list(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        email_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        folder: NotGivenOr[str] = NOT_GIVEN,
        direction: NotGivenOr[str] = NOT_GIVEN,
        from_: NotGivenOr[str] = NOT_GIVEN,
        address: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        unseen: NotGivenOr[bool] = NOT_GIVEN,
        snoozed: NotGivenOr[str] = NOT_GIVEN,
        awaiting_reply: NotGivenOr[bool] = NOT_GIVEN,
        agent_drafts: NotGivenOr[bool] = NOT_GIVEN,
        uncategorized: NotGivenOr[bool] = NOT_GIVEN,
        category_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        automated: NotGivenOr[bool] = NOT_GIVEN,
        include_archived: NotGivenOr[bool] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        since: NotGivenOr[str] = NOT_GIVEN,
        until: NotGivenOr[str] = NOT_GIVEN,
        sort: NotGivenOr[str] = NOT_GIVEN,
        read_state: NotGivenOr[str] = NOT_GIVEN,
        waiting_on_me: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[MessagePreview]:
        """List inbox messages, newest first (auto-paginating).

        Args:
            limit: Page size.
            cursor: Pagination cursor.
            email_ids: Restrict to these mailbox (email account) ids.
            folder: Canonical folder scope: ``inbox``, ``sent``, ``drafts``,
                ``archive``, ``spam`` or ``trash``. Omit for every folder
                except ``spam`` and ``trash``.
            direction: ``"sent"`` or ``"received"``.
            from_: Match the sender address.
            address: Match either side of the conversation.
            subject: Match the subject.
            unseen: Legacy unread filter; ``True`` is the same as
                ``read_state="unread"``, which takes precedence.
            snoozed: ``"only"`` or ``"exclude"`` to include or hide snoozed
                threads.
            awaiting_reply: Only threads waiting on a reply from you.
            agent_drafts: Only threads with a pending inbox-agent draft.
            uncategorized: Only threads carrying no conversation labels.
            category_ids: Only threads carrying any of these labels.
            tag_ids: Only mail in mailboxes carrying any of these mailbox
                tag ids. Ids that are not UUIDs are dropped.
            automated: ``True`` lists only conversations no person wrote in,
                ``False`` leaves them out; omit for both.
            include_archived: Also return conversations that were filed
                (archived).
            campaign_id: Only conversations of this campaign.
            contact_id: Only conversations with this contact.
            since: Lower bound on the message date (RFC 3339).
            until: Upper bound on the message date (RFC 3339).
            sort: ``newest`` (default) or ``oldest``, by each conversation's
                latest matching message. Keep it the same across pages.
            read_state: ``unread`` (threads with an unread matching message)
                or ``read`` (every matching message read); omit for both.
            waiting_on_me: ``True`` lists conversations whose last Inbox or
                Sent message came from outside the workspace and is still in
                Inbox. Use it with ``folder="inbox"`` or *email_ids*; message
                searches, other folders, *include_archived*, *direction* and
                *awaiting_reply* are refused with ``invalid_filter``.
        """
        return self._get_api_list(
            "/unibox",
            model=MessagePreview,
            query=_list_query(
                limit=limit,
                cursor=cursor,
                email_ids=email_ids,
                folder=folder,
                direction=direction,
                from_=from_,
                address=address,
                subject=subject,
                unseen=unseen,
                snoozed=snoozed,
                awaiting_reply=awaiting_reply,
                agent_drafts=agent_drafts,
                uncategorized=uncategorized,
                category_ids=category_ids,
                tag_ids=tag_ids,
                automated=automated,
                include_archived=include_archived,
                campaign_id=campaign_id,
                contact_id=contact_id,
                since=since,
                until=until,
                sort=sort,
                read_state=read_state,
                waiting_on_me=waiting_on_me,
            ),
            options=options,
        )

    def waiting_on_me(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        email_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        unseen: NotGivenOr[bool] = NOT_GIVEN,
        snoozed: NotGivenOr[str] = NOT_GIVEN,
        agent_drafts: NotGivenOr[bool] = NOT_GIVEN,
        uncategorized: NotGivenOr[bool] = NOT_GIVEN,
        category_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        automated: NotGivenOr[bool] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        since: NotGivenOr[str] = NOT_GIVEN,
        until: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[MessagePreview]:
        """List Inbox conversations waiting on your reply (auto-paginating).

        Conversations whose last Inbox or Sent message came from outside the
        workspace and that are still in the Inbox. A confirmed reply counts
        even before its Sent copy syncs. Takes the Inbox and mailbox filters
        of :meth:`list`; other folders, archived mail, ``direction``,
        ``awaiting_reply`` and message searches are refused there, so they are
        not offered here. Requires the ``READ_UNIBOX`` permission.
        """
        return self._get_api_list(
            "/unibox/waiting-on-me",
            model=MessagePreview,
            query=_list_query(
                limit=limit,
                cursor=cursor,
                email_ids=email_ids,
                folder=NOT_GIVEN,
                direction=NOT_GIVEN,
                from_=NOT_GIVEN,
                address=NOT_GIVEN,
                subject=NOT_GIVEN,
                unseen=unseen,
                snoozed=snoozed,
                awaiting_reply=NOT_GIVEN,
                agent_drafts=agent_drafts,
                uncategorized=uncategorized,
                category_ids=category_ids,
                tag_ids=tag_ids,
                automated=automated,
                include_archived=NOT_GIVEN,
                campaign_id=campaign_id,
                contact_id=contact_id,
                since=since,
                until=until,
            ),
            options=options,
        )

    def retrieve(
        self,
        message_id: str,
        *,
        mark_seen: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> Message:
        """Retrieve a single message by id.

        Opening a message marks it read, here and in the mailbox itself.
        Requires the ``READ_UNIBOX`` permission.

        Args:
            message_id: The stored message id.
            mark_seen: ``False`` leaves the read state unchanged. An older
                server ignores it.
        """
        return self._get(
            f"/unibox/{message_id}",
            cast_to=Message,
            query={"mark_seen": mark_seen},
            options=options,
        )

    def reply_history(
        self, message_id: str, *, options: RequestOptions | None = None
    ) -> ReplyHistory:
        """Preview the earlier messages a quoted reply can carry.

        Review the text, then pass the ids in order to :meth:`reply` as
        *quote_history_ids*, with *message_id* as *quote_message_id*. Leaves
        every read state unchanged. Requires the ``READ_UNIBOX`` permission.

        Args:
            message_id: The stored message being answered.
        """
        return self._get(
            f"/unibox/{message_id}/reply-history",
            cast_to=ReplyHistory,
            options=options,
        )

    def thread(
        self,
        *,
        thread_id: NotGivenOr[str] = NOT_GIVEN,
        email_id: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[MessagePreview]:
        """List a conversation's messages, oldest first (auto-paginating).

        Rows carry the same shape as the inbox list; fetch a message with
        :meth:`retrieve` for its body.

        Args:
            thread_id: The thread to expand.
            email_id: The mailbox the thread belongs to. Omit to read the
                thread across every mailbox in the organization.
        """
        return self._get_api_list(
            "/unibox/thread",
            model=MessagePreview,
            query={
                "thread_id": thread_id,
                "email_id": email_id,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    def count(
        self,
        *,
        email_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> UnseenCount:
        """Return the unread count, optionally scoped to one mailbox."""
        return self._get(
            "/unibox/count",
            cast_to=UnseenCount,
            query={"email_id": email_id},
            options=options,
        )

    def overview(self, *, options: RequestOptions | None = None) -> UniboxOverview:
        """Return the inbox roll-up (unread, today, week, snoozed, per-mailbox)."""
        return self._get("/unibox/overview", cast_to=UniboxOverview, options=options)

    # -- labels + read state -------------------------------------------------
    def list_thread_labels(
        self, *, thread_id: str, options: RequestOptions | None = None
    ) -> ThreadLabels:
        """Return the conversation labels on a thread."""
        return self._get(
            "/unibox/thread/labels",
            cast_to=ThreadLabels,
            query={"thread_id": thread_id},
            options=options,
        )

    def set_thread_labels(
        self,
        *,
        thread_id: str,
        category_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> ThreadLabels:
        """Replace a thread's conversation labels wholesale.

        This is a ``PUT``: *category_ids* is the desired final set, so retries
        are safe and passing an empty list clears every label.
        """
        return self._put(
            "/unibox/thread/labels",
            cast_to=ThreadLabels,
            body={"thread_id": thread_id, "category_ids": list(category_ids)},
            options=options,
        )

    def mark_seen(
        self,
        *,
        email_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        folder: NotGivenOr[str] = NOT_GIVEN,
        seen: bool = True,
        options: RequestOptions | None = None,
    ) -> SeenResult:
        """Mark up to 500 messages as read or unread.

        Args:
            email_ids: The message ids to update (max 500).
            folder: Instead of listing ids, mark every unread message in this
                folder across the whole workspace.
            seen: ``True`` to mark read, ``False`` to mark unread.
        """
        return self._patch(
            "/unibox/seen",
            cast_to=SeenResult,
            body=drop_not_given(
                {
                    "email_ids": (
                        list(email_ids) if is_given(email_ids) else NOT_GIVEN
                    ),
                    "folder": folder,
                    "seen": seen,
                }
            ),
            options=options,
        )

    # -- sending -------------------------------------------------------------
    def reply(
        self,
        *,
        email_account_id: str,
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
        forward_message_id: NotGivenOr[str] = NOT_GIVEN,
        quote_message_id: NotGivenOr[str] = NOT_GIVEN,
        quote_history_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SendResult:
        """Send a reply, or forward a stored message, from a connected mailbox.

        Requires the ``WRITE_UNIBOX`` permission, plus ``READ_UNIBOX`` to
        forward or quote a message.

        Args:
            email_account_id: The mailbox to send from.
            to: Recipient addresses (at least one).
            subject: The reply subject.
            body_html: The HTML body.
            body_plain: The plain-text body.
            in_reply_to: ``Message-ID`` values this reply threads under.
            thread_id: The thread being replied to.
            send_mode: ``"instant"`` (the default) or ``"scheduled"``.
            scheduled_at: When to send, for ``send_mode="scheduled"``
                (RFC 3339).
            forward_message_id: Makes this a forward of that stored message,
                which goes out under the body and signature.
            quote_message_id: Quote that stored message under the reply, the
                way mail clients do. Ignored on a forward. A message whose
                full body is not stored is not quoted.
            quote_history_ids: Earlier messages to quote as well: the ids from
                :meth:`reply_history`, in order. Needs *quote_message_id* and
                its *thread_id*; a list that no longer matches answers
                ``400``.
        """
        return self._post(
            "/unibox/reply",
            cast_to=SendResult,
            body=_reply_body(
                email_account_id=email_account_id,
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
                forward_message_id=forward_message_id,
                quote_message_id=quote_message_id,
                quote_history_ids=quote_history_ids,
            ),
            options=options,
        )

    def draft_reply(
        self,
        *,
        thread_id: str,
        instruction: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> GeneratedDraft:
        """Generate a reply draft grounded in the thread. Charges AI credits.

        Never sends: pass the returned ``text`` to :meth:`reply` when you are
        happy with it.
        """
        return self._post(
            "/unibox/reply/draft",
            cast_to=GeneratedDraft,
            body=drop_not_given({"thread_id": thread_id, "instruction": instruction}),
            options=options,
        )

    def compose_candidates(
        self,
        *,
        to: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ComposeCandidates:
        """Score the mailboxes available for composing to *to*.

        Args:
            to: The recipient address. Omit for an unscored mailbox list.
        """
        return self._get(
            "/unibox/compose/candidates",
            cast_to=ComposeCandidates,
            query={"to": to},
            options=options,
        )

    def compose(
        self,
        *,
        to: Sequence[str],
        subject: str,
        email_account_id: NotGivenOr[str] = NOT_GIVEN,
        from_tag_id: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        send_mode: NotGivenOr[str] = NOT_GIVEN,
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ComposeResult:
        """Send a brand-new outbound email.

        Omit *email_account_id* to let the server pick the best mailbox
        (auto mode); pass *from_tag_id* to restrict that choice to a mailbox
        tag.
        """
        return self._post(
            "/unibox/compose",
            cast_to=ComposeResult,
            body=_compose_body(
                to=to,
                subject=subject,
                email_account_id=email_account_id,
                from_tag_id=from_tag_id,
                body_html=body_html,
                body_plain=body_plain,
                cc=cc,
                bcc=bcc,
                send_mode=send_mode,
                scheduled_at=scheduled_at,
            ),
            options=options,
        )

    def draft_compose(
        self,
        *,
        to: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        instruction: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> GeneratedDraft:
        """Generate a cold-outreach draft for *to*. Charges AI credits.

        Grounded in the contact record, prior history, and the organization's
        voice profile. Never sends.
        """
        return self._post(
            "/unibox/compose/draft",
            cast_to=GeneratedDraft,
            body=drop_not_given(
                {"to": to, "subject": subject, "instruction": instruction}
            ),
            options=options,
        )

    # -- autosaved compose drafts -------------------------------------------
    def list_drafts(
        self, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[ComposeDraft]:
        """List your autosaved compose drafts."""
        return self._get_api_list("/unibox/drafts", model=ComposeDraft, options=options)

    def save_draft(
        self,
        draft_id: str,
        *,
        email_account_id: NotGivenOr[str] = NOT_GIVEN,
        to: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ComposeDraftSaved:
        """Upsert an autosaved compose draft.

        *draft_id* is client-generated, which makes the call idempotent and
        safe to fire from a debounced autosave.
        """
        return self._put(
            f"/unibox/drafts/{draft_id}",
            cast_to=ComposeDraftSaved,
            body=_draft_body(
                email_account_id=email_account_id,
                to=to,
                cc=cc,
                bcc=bcc,
                subject=subject,
                body=body,
            ),
            options=options,
        )

    def delete_draft(
        self, draft_id: str, *, options: RequestOptions | None = None
    ) -> ComposeDraftDeleted:
        """Delete an autosaved compose draft."""
        return self._delete(
            f"/unibox/drafts/{draft_id}", cast_to=ComposeDraftDeleted, options=options
        )

    # -- inbox agent drafts --------------------------------------------------
    def list_agent_drafts(
        self,
        *,
        thread_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[AgentDraft]:
        """List the inbox agent's pending drafts, newest first.

        Without *thread_id* this is up to 100 pending drafts across the
        workspace. Requires the ``read_unibox`` scope.

        Args:
            thread_id: Only the pending drafts of this conversation.
            options: Per-request overrides.
        """
        return self._get_api_list(
            "/unibox/agent-drafts",
            model=AgentDraft,
            query=drop_not_given({"thread_id": thread_id}),
            options=options,
        )

    def approve_agent_draft(
        self,
        draft_id: str,
        *,
        body: NotGivenOr[str] = NOT_GIVEN,
        expected_subject: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SendResult:
        """Approve an agent draft and send it.

        Args:
            draft_id: The draft to approve.
            body: An edited body to send instead of the drafted one.
            expected_subject: The subject you reviewed (``""`` for none). The
                draft is sent only while it still carries it, and otherwise
                answers ``409`` ``draft_changed``. Needs *body*. An older
                server ignores it.
        """
        return self._post(
            f"/unibox/agent-drafts/{draft_id}/approve",
            cast_to=SendResult,
            body=drop_not_given({"body": body, "expected_subject": expected_subject}),
            options=options,
        )

    def discard_agent_draft(
        self, draft_id: str, *, options: RequestOptions | None = None
    ) -> AgentDraftDiscarded:
        """Discard an agent draft without sending."""
        return self._post(
            f"/unibox/agent-drafts/{draft_id}/discard",
            cast_to=AgentDraftDiscarded,
            options=options,
        )

    # -- filing and thread drafts --------------------------------------------
    def move_folder(
        self,
        *,
        folder: str,
        email_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        thread_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> FolderMove:
        """Re-file messages or whole conversations into a folder.

        The body names the destination, not a change, so a retry converges.
        Where the mailbox has ``relay_folder_moves`` on (the default), the move
        is relayed to the provider after the response, best-effort.

        Requires the ``WRITE_UNIBOX`` permission.

        Args:
            folder: ``"inbox"``, ``"archive"`` or ``"trash"``. ``sent``,
                ``drafts`` and ``spam`` are placements a provider reaches and
                are refused with a ``400``.
            email_ids: Message ids to file (max 500).
            thread_ids: Conversations to file (max 500). Prefer these when you
                have one: filing part of a conversation leaves it listed,
                because a thread shows wherever any message of it still sits.
        """
        return self._patch(
            "/unibox/folder",
            cast_to=FolderMove,
            body=drop_not_given(
                {
                    "email_ids": (
                        list(email_ids) if is_given(email_ids) else NOT_GIVEN
                    ),
                    "thread_ids": (
                        list(thread_ids) if is_given(thread_ids) else NOT_GIVEN
                    ),
                    "folder": folder,
                }
            ),
            options=options,
        )

    def upsert_thread_draft(
        self,
        *,
        thread_id: str,
        body: str,
        source: str,
        intent_class: NotGivenOr[str] = NOT_GIVEN,
        confidence: NotGivenOr[float] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AgentDraftUpserted:
        """Hand in a reply you wrote, for the team to review in Drafts.

        The draft answers the newest message on the thread that came from
        someone else. It replaces the body of the thread's pending draft, or
        creates a pending draft addressed to that sender with the subject
        ``Re: ...``; if the pending draft answered an *older* message it is
        pointed at the newest one under a new ``id``, so an approval of the
        version that answered the older message sends nothing. It never sends
        and never changes an approved or discarded draft, and repeating the
        call is safe.

        Requires the ``WRITE_UNIBOX`` permission. A key limited to certain
        mailboxes can only draft on threads that arrive in them.

        Args:
            thread_id: The thread to answer (at most 998 characters).
            body: The reply, plain text, up to 8000 characters.
            source: A short label naming the tool that wrote it (letters,
                digits, dot, dash or underscore; at most 40), kept as the
                draft's ``model``.
            intent_class: An optional classification (at most 40 characters).
            confidence: An optional score from 0 to 1.

        Raises:
            NotFoundError: ``thread_not_found`` when the workspace has no
                inbound message on the thread.
            ConflictError: ``already_sent`` when an approved draft already
                answers the newest inbound message, or ``draft_discarded``
                when a discarded one does. Nothing is changed. A reply that
                arrives later gets a fresh pending draft.
        """
        return self._put(
            "/unibox/ai-drafts/by-thread",
            cast_to=AgentDraftUpserted,
            body=drop_not_given(
                {
                    "thread_id": thread_id,
                    "body": body,
                    "source": source,
                    "intent_class": intent_class,
                    "confidence": confidence,
                }
            ),
            options=options,
        )

    # -- snoozes -------------------------------------------------------------
    def list_snoozes(
        self, *, options: RequestOptions | None = None
    ) -> SyncCursorPage[Snooze]:
        """List your active thread snoozes."""
        return self._get_api_list("/unibox/snoozes", model=Snooze, options=options)

    def snooze(
        self,
        *,
        thread_id: str,
        snoozed_until: str,
        options: RequestOptions | None = None,
    ) -> Snooze:
        """Hide a thread from the inbox until *snoozed_until* (RFC 3339).

        Snoozing an already-snoozed thread moves the wake time rather than
        creating a second snooze.
        """
        return self._post(
            "/unibox/snooze",
            cast_to=Snooze,
            body={"thread_id": thread_id, "snoozed_until": snoozed_until},
            options=options,
        )

    def unsnooze(
        self, *, thread_id: str, options: RequestOptions | None = None
    ) -> SnoozeDeleted:
        """Un-snooze a thread. Succeeds even if it was not snoozed."""
        return self._delete(
            "/unibox/snooze",
            cast_to=SnoozeDeleted,
            query={"thread_id": thread_id},
            options=options,
        )

    # -- scheduled sends -----------------------------------------------------
    def list_scheduled(
        self,
        *,
        thread_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[ScheduledSend]:
        """List pending scheduled sends, optionally scoped to one thread."""
        return self._get_api_list(
            "/unibox/scheduled",
            model=ScheduledSend,
            query={"thread_id": thread_id},
            options=options,
        )

    def cancel_scheduled(
        self, task_id: str, *, options: RequestOptions | None = None
    ) -> ScheduledSendCancelled:
        """Cancel a pending scheduled send."""
        return self._delete(
            f"/unibox/scheduled/{task_id}",
            cast_to=ScheduledSendCancelled,
            options=options,
        )


class AsyncUnibox(AsyncAPIResource):
    """Asynchronous ``unibox`` resource."""

    # -- reading ------------------------------------------------------------
    def list(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        email_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        folder: NotGivenOr[str] = NOT_GIVEN,
        direction: NotGivenOr[str] = NOT_GIVEN,
        from_: NotGivenOr[str] = NOT_GIVEN,
        address: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        unseen: NotGivenOr[bool] = NOT_GIVEN,
        snoozed: NotGivenOr[str] = NOT_GIVEN,
        awaiting_reply: NotGivenOr[bool] = NOT_GIVEN,
        agent_drafts: NotGivenOr[bool] = NOT_GIVEN,
        uncategorized: NotGivenOr[bool] = NOT_GIVEN,
        category_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        automated: NotGivenOr[bool] = NOT_GIVEN,
        include_archived: NotGivenOr[bool] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        since: NotGivenOr[str] = NOT_GIVEN,
        until: NotGivenOr[str] = NOT_GIVEN,
        sort: NotGivenOr[str] = NOT_GIVEN,
        read_state: NotGivenOr[str] = NOT_GIVEN,
        waiting_on_me: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[MessagePreview]:
        """List inbox messages, newest first (auto-paginating).

        Args:
            limit: Page size.
            cursor: Pagination cursor.
            email_ids: Restrict to these mailbox (email account) ids.
            folder: Canonical folder scope: ``inbox``, ``sent``, ``drafts``,
                ``archive``, ``spam`` or ``trash``. Omit for every folder
                except ``spam`` and ``trash``.
            direction: ``"sent"`` or ``"received"``.
            from_: Match the sender address.
            address: Match either side of the conversation.
            subject: Match the subject.
            unseen: Legacy unread filter; ``True`` is the same as
                ``read_state="unread"``, which takes precedence.
            snoozed: ``"only"`` or ``"exclude"`` to include or hide snoozed
                threads.
            awaiting_reply: Only threads waiting on a reply from you.
            agent_drafts: Only threads with a pending inbox-agent draft.
            uncategorized: Only threads carrying no conversation labels.
            category_ids: Only threads carrying any of these labels.
            tag_ids: Only mail in mailboxes carrying any of these mailbox
                tag ids. Ids that are not UUIDs are dropped.
            automated: ``True`` lists only conversations no person wrote in,
                ``False`` leaves them out; omit for both.
            include_archived: Also return conversations that were filed
                (archived).
            campaign_id: Only conversations of this campaign.
            contact_id: Only conversations with this contact.
            since: Lower bound on the message date (RFC 3339).
            until: Upper bound on the message date (RFC 3339).
            sort: ``newest`` (default) or ``oldest``, by each conversation's
                latest matching message. Keep it the same across pages.
            read_state: ``unread`` (threads with an unread matching message)
                or ``read`` (every matching message read); omit for both.
            waiting_on_me: ``True`` lists conversations whose last Inbox or
                Sent message came from outside the workspace and is still in
                Inbox. Use it with ``folder="inbox"`` or *email_ids*; message
                searches, other folders, *include_archived*, *direction* and
                *awaiting_reply* are refused with ``invalid_filter``.
        """
        return self._get_api_list(
            "/unibox",
            model=MessagePreview,
            query=_list_query(
                limit=limit,
                cursor=cursor,
                email_ids=email_ids,
                folder=folder,
                direction=direction,
                from_=from_,
                address=address,
                subject=subject,
                unseen=unseen,
                snoozed=snoozed,
                awaiting_reply=awaiting_reply,
                agent_drafts=agent_drafts,
                uncategorized=uncategorized,
                category_ids=category_ids,
                tag_ids=tag_ids,
                automated=automated,
                include_archived=include_archived,
                campaign_id=campaign_id,
                contact_id=contact_id,
                since=since,
                until=until,
                sort=sort,
                read_state=read_state,
                waiting_on_me=waiting_on_me,
            ),
            options=options,
        )

    def waiting_on_me(
        self,
        *,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        email_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        unseen: NotGivenOr[bool] = NOT_GIVEN,
        snoozed: NotGivenOr[str] = NOT_GIVEN,
        agent_drafts: NotGivenOr[bool] = NOT_GIVEN,
        uncategorized: NotGivenOr[bool] = NOT_GIVEN,
        category_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        automated: NotGivenOr[bool] = NOT_GIVEN,
        campaign_id: NotGivenOr[str] = NOT_GIVEN,
        contact_id: NotGivenOr[str] = NOT_GIVEN,
        since: NotGivenOr[str] = NOT_GIVEN,
        until: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[MessagePreview]:
        """List Inbox conversations waiting on your reply (auto-paginating).

        Conversations whose last Inbox or Sent message came from outside the
        workspace and that are still in the Inbox. A confirmed reply counts
        even before its Sent copy syncs. Takes the Inbox and mailbox filters
        of :meth:`list`; other folders, archived mail, ``direction``,
        ``awaiting_reply`` and message searches are refused there, so they are
        not offered here. Requires the ``READ_UNIBOX`` permission.
        """
        return self._get_api_list(
            "/unibox/waiting-on-me",
            model=MessagePreview,
            query=_list_query(
                limit=limit,
                cursor=cursor,
                email_ids=email_ids,
                folder=NOT_GIVEN,
                direction=NOT_GIVEN,
                from_=NOT_GIVEN,
                address=NOT_GIVEN,
                subject=NOT_GIVEN,
                unseen=unseen,
                snoozed=snoozed,
                awaiting_reply=NOT_GIVEN,
                agent_drafts=agent_drafts,
                uncategorized=uncategorized,
                category_ids=category_ids,
                tag_ids=tag_ids,
                automated=automated,
                include_archived=NOT_GIVEN,
                campaign_id=campaign_id,
                contact_id=contact_id,
                since=since,
                until=until,
            ),
            options=options,
        )

    async def retrieve(
        self,
        message_id: str,
        *,
        mark_seen: NotGivenOr[bool] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> Message:
        """Retrieve a single message by id.

        Opening a message marks it read, here and in the mailbox itself.
        Requires the ``READ_UNIBOX`` permission.

        Args:
            message_id: The stored message id.
            mark_seen: ``False`` leaves the read state unchanged. An older
                server ignores it.
        """
        return await self._get(
            f"/unibox/{message_id}",
            cast_to=Message,
            query={"mark_seen": mark_seen},
            options=options,
        )

    async def reply_history(
        self, message_id: str, *, options: RequestOptions | None = None
    ) -> ReplyHistory:
        """Preview the earlier messages a quoted reply can carry.

        Review the text, then pass the ids in order to :meth:`reply` as
        *quote_history_ids*, with *message_id* as *quote_message_id*. Leaves
        every read state unchanged. Requires the ``READ_UNIBOX`` permission.

        Args:
            message_id: The stored message being answered.
        """
        return await self._get(
            f"/unibox/{message_id}/reply-history",
            cast_to=ReplyHistory,
            options=options,
        )

    def thread(
        self,
        *,
        thread_id: NotGivenOr[str] = NOT_GIVEN,
        email_id: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[MessagePreview]:
        """List a conversation's messages, oldest first (auto-paginating).

        Rows carry the same shape as the inbox list; fetch a message with
        :meth:`retrieve` for its body.

        Args:
            thread_id: The thread to expand.
            email_id: The mailbox the thread belongs to. Omit to read the
                thread across every mailbox in the organization.
        """
        return self._get_api_list(
            "/unibox/thread",
            model=MessagePreview,
            query={
                "thread_id": thread_id,
                "email_id": email_id,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    async def count(
        self,
        *,
        email_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> UnseenCount:
        """Return the unread count, optionally scoped to one mailbox."""
        return await self._get(
            "/unibox/count",
            cast_to=UnseenCount,
            query={"email_id": email_id},
            options=options,
        )

    async def overview(
        self, *, options: RequestOptions | None = None
    ) -> UniboxOverview:
        """Return the inbox roll-up (unread, today, week, snoozed, per-mailbox)."""
        return await self._get(
            "/unibox/overview", cast_to=UniboxOverview, options=options
        )

    # -- labels + read state -------------------------------------------------
    async def list_thread_labels(
        self, *, thread_id: str, options: RequestOptions | None = None
    ) -> ThreadLabels:
        """Return the conversation labels on a thread."""
        return await self._get(
            "/unibox/thread/labels",
            cast_to=ThreadLabels,
            query={"thread_id": thread_id},
            options=options,
        )

    async def set_thread_labels(
        self,
        *,
        thread_id: str,
        category_ids: Sequence[str],
        options: RequestOptions | None = None,
    ) -> ThreadLabels:
        """Replace a thread's conversation labels wholesale.

        This is a ``PUT``: *category_ids* is the desired final set, so retries
        are safe and passing an empty list clears every label.
        """
        return await self._put(
            "/unibox/thread/labels",
            cast_to=ThreadLabels,
            body={"thread_id": thread_id, "category_ids": list(category_ids)},
            options=options,
        )

    async def mark_seen(
        self,
        *,
        email_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        folder: NotGivenOr[str] = NOT_GIVEN,
        seen: bool = True,
        options: RequestOptions | None = None,
    ) -> SeenResult:
        """Mark up to 500 messages as read or unread.

        Args:
            email_ids: The message ids to update (max 500).
            folder: Instead of listing ids, mark every unread message in this
                folder across the whole workspace.
            seen: ``True`` to mark read, ``False`` to mark unread.
        """
        return await self._patch(
            "/unibox/seen",
            cast_to=SeenResult,
            body=drop_not_given(
                {
                    "email_ids": (
                        list(email_ids) if is_given(email_ids) else NOT_GIVEN
                    ),
                    "folder": folder,
                    "seen": seen,
                }
            ),
            options=options,
        )

    # -- sending -------------------------------------------------------------
    async def reply(
        self,
        *,
        email_account_id: str,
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
        forward_message_id: NotGivenOr[str] = NOT_GIVEN,
        quote_message_id: NotGivenOr[str] = NOT_GIVEN,
        quote_history_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SendResult:
        """Send a reply, or forward a stored message, from a connected mailbox.

        Requires the ``WRITE_UNIBOX`` permission, plus ``READ_UNIBOX`` to
        forward or quote a message.

        Args:
            email_account_id: The mailbox to send from.
            to: Recipient addresses (at least one).
            subject: The reply subject.
            body_html: The HTML body.
            body_plain: The plain-text body.
            in_reply_to: ``Message-ID`` values this reply threads under.
            thread_id: The thread being replied to.
            send_mode: ``"instant"`` (the default) or ``"scheduled"``.
            scheduled_at: When to send, for ``send_mode="scheduled"``
                (RFC 3339).
            forward_message_id: Makes this a forward of that stored message,
                which goes out under the body and signature.
            quote_message_id: Quote that stored message under the reply, the
                way mail clients do. Ignored on a forward. A message whose
                full body is not stored is not quoted.
            quote_history_ids: Earlier messages to quote as well: the ids from
                :meth:`reply_history`, in order. Needs *quote_message_id* and
                its *thread_id*; a list that no longer matches answers
                ``400``.
        """
        return await self._post(
            "/unibox/reply",
            cast_to=SendResult,
            body=_reply_body(
                email_account_id=email_account_id,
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
                forward_message_id=forward_message_id,
                quote_message_id=quote_message_id,
                quote_history_ids=quote_history_ids,
            ),
            options=options,
        )

    async def draft_reply(
        self,
        *,
        thread_id: str,
        instruction: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> GeneratedDraft:
        """Generate a reply draft grounded in the thread. Charges AI credits.

        Never sends: pass the returned ``text`` to :meth:`reply` when you are
        happy with it.
        """
        return await self._post(
            "/unibox/reply/draft",
            cast_to=GeneratedDraft,
            body=drop_not_given({"thread_id": thread_id, "instruction": instruction}),
            options=options,
        )

    async def compose_candidates(
        self,
        *,
        to: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ComposeCandidates:
        """Score the mailboxes available for composing to *to*.

        Args:
            to: The recipient address. Omit for an unscored mailbox list.
        """
        return await self._get(
            "/unibox/compose/candidates",
            cast_to=ComposeCandidates,
            query={"to": to},
            options=options,
        )

    async def compose(
        self,
        *,
        to: Sequence[str],
        subject: str,
        email_account_id: NotGivenOr[str] = NOT_GIVEN,
        from_tag_id: NotGivenOr[str] = NOT_GIVEN,
        body_html: NotGivenOr[str] = NOT_GIVEN,
        body_plain: NotGivenOr[str] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        send_mode: NotGivenOr[str] = NOT_GIVEN,
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ComposeResult:
        """Send a brand-new outbound email.

        Omit *email_account_id* to let the server pick the best mailbox
        (auto mode); pass *from_tag_id* to restrict that choice to a mailbox
        tag.
        """
        return await self._post(
            "/unibox/compose",
            cast_to=ComposeResult,
            body=_compose_body(
                to=to,
                subject=subject,
                email_account_id=email_account_id,
                from_tag_id=from_tag_id,
                body_html=body_html,
                body_plain=body_plain,
                cc=cc,
                bcc=bcc,
                send_mode=send_mode,
                scheduled_at=scheduled_at,
            ),
            options=options,
        )

    async def draft_compose(
        self,
        *,
        to: NotGivenOr[str] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        instruction: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> GeneratedDraft:
        """Generate a cold-outreach draft for *to*. Charges AI credits.

        Grounded in the contact record, prior history, and the organization's
        voice profile. Never sends.
        """
        return await self._post(
            "/unibox/compose/draft",
            cast_to=GeneratedDraft,
            body=drop_not_given(
                {"to": to, "subject": subject, "instruction": instruction}
            ),
            options=options,
        )

    # -- autosaved compose drafts -------------------------------------------
    def list_drafts(
        self, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[ComposeDraft]:
        """List your autosaved compose drafts."""
        return self._get_api_list("/unibox/drafts", model=ComposeDraft, options=options)

    async def save_draft(
        self,
        draft_id: str,
        *,
        email_account_id: NotGivenOr[str] = NOT_GIVEN,
        to: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        cc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        bcc: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        subject: NotGivenOr[str] = NOT_GIVEN,
        body: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> ComposeDraftSaved:
        """Upsert an autosaved compose draft.

        *draft_id* is client-generated, which makes the call idempotent and
        safe to fire from a debounced autosave.
        """
        return await self._put(
            f"/unibox/drafts/{draft_id}",
            cast_to=ComposeDraftSaved,
            body=_draft_body(
                email_account_id=email_account_id,
                to=to,
                cc=cc,
                bcc=bcc,
                subject=subject,
                body=body,
            ),
            options=options,
        )

    async def delete_draft(
        self, draft_id: str, *, options: RequestOptions | None = None
    ) -> ComposeDraftDeleted:
        """Delete an autosaved compose draft."""
        return await self._delete(
            f"/unibox/drafts/{draft_id}", cast_to=ComposeDraftDeleted, options=options
        )

    # -- inbox agent drafts --------------------------------------------------
    def list_agent_drafts(
        self,
        *,
        thread_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[AgentDraft]:
        """List the inbox agent's pending drafts, newest first.

        Without *thread_id* this is up to 100 pending drafts across the
        workspace. Requires the ``read_unibox`` scope.

        Args:
            thread_id: Only the pending drafts of this conversation.
            options: Per-request overrides.
        """
        return self._get_api_list(
            "/unibox/agent-drafts",
            model=AgentDraft,
            query=drop_not_given({"thread_id": thread_id}),
            options=options,
        )

    async def approve_agent_draft(
        self,
        draft_id: str,
        *,
        body: NotGivenOr[str] = NOT_GIVEN,
        expected_subject: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> SendResult:
        """Approve an agent draft and send it.

        Args:
            draft_id: The draft to approve.
            body: An edited body to send instead of the drafted one.
            expected_subject: The subject you reviewed (``""`` for none). The
                draft is sent only while it still carries it, and otherwise
                answers ``409`` ``draft_changed``. Needs *body*. An older
                server ignores it.
        """
        return await self._post(
            f"/unibox/agent-drafts/{draft_id}/approve",
            cast_to=SendResult,
            body=drop_not_given({"body": body, "expected_subject": expected_subject}),
            options=options,
        )

    async def discard_agent_draft(
        self, draft_id: str, *, options: RequestOptions | None = None
    ) -> AgentDraftDiscarded:
        """Discard an agent draft without sending."""
        return await self._post(
            f"/unibox/agent-drafts/{draft_id}/discard",
            cast_to=AgentDraftDiscarded,
            options=options,
        )

    # -- filing and thread drafts --------------------------------------------
    async def move_folder(
        self,
        *,
        folder: str,
        email_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        thread_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> FolderMove:
        """Re-file messages or whole conversations into a folder.

        The body names the destination, not a change, so a retry converges.
        Where the mailbox has ``relay_folder_moves`` on (the default), the move
        is relayed to the provider after the response, best-effort.

        Requires the ``WRITE_UNIBOX`` permission.

        Args:
            folder: ``"inbox"``, ``"archive"`` or ``"trash"``. ``sent``,
                ``drafts`` and ``spam`` are placements a provider reaches and
                are refused with a ``400``.
            email_ids: Message ids to file (max 500).
            thread_ids: Conversations to file (max 500). Prefer these when you
                have one: filing part of a conversation leaves it listed,
                because a thread shows wherever any message of it still sits.
        """
        return await self._patch(
            "/unibox/folder",
            cast_to=FolderMove,
            body=drop_not_given(
                {
                    "email_ids": (
                        list(email_ids) if is_given(email_ids) else NOT_GIVEN
                    ),
                    "thread_ids": (
                        list(thread_ids) if is_given(thread_ids) else NOT_GIVEN
                    ),
                    "folder": folder,
                }
            ),
            options=options,
        )

    async def upsert_thread_draft(
        self,
        *,
        thread_id: str,
        body: str,
        source: str,
        intent_class: NotGivenOr[str] = NOT_GIVEN,
        confidence: NotGivenOr[float] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AgentDraftUpserted:
        """Hand in a reply you wrote, for the team to review in Drafts.

        The draft answers the newest message on the thread that came from
        someone else. It replaces the body of the thread's pending draft, or
        creates a pending draft addressed to that sender with the subject
        ``Re: ...``; if the pending draft answered an *older* message it is
        pointed at the newest one under a new ``id``, so an approval of the
        version that answered the older message sends nothing. It never sends
        and never changes an approved or discarded draft, and repeating the
        call is safe.

        Requires the ``WRITE_UNIBOX`` permission. A key limited to certain
        mailboxes can only draft on threads that arrive in them.

        Args:
            thread_id: The thread to answer (at most 998 characters).
            body: The reply, plain text, up to 8000 characters.
            source: A short label naming the tool that wrote it (letters,
                digits, dot, dash or underscore; at most 40), kept as the
                draft's ``model``.
            intent_class: An optional classification (at most 40 characters).
            confidence: An optional score from 0 to 1.

        Raises:
            NotFoundError: ``thread_not_found`` when the workspace has no
                inbound message on the thread.
            ConflictError: ``already_sent`` when an approved draft already
                answers the newest inbound message, or ``draft_discarded``
                when a discarded one does. Nothing is changed. A reply that
                arrives later gets a fresh pending draft.
        """
        return await self._put(
            "/unibox/ai-drafts/by-thread",
            cast_to=AgentDraftUpserted,
            body=drop_not_given(
                {
                    "thread_id": thread_id,
                    "body": body,
                    "source": source,
                    "intent_class": intent_class,
                    "confidence": confidence,
                }
            ),
            options=options,
        )

    # -- snoozes -------------------------------------------------------------
    def list_snoozes(
        self, *, options: RequestOptions | None = None
    ) -> AsyncPaginator[Snooze]:
        """List your active thread snoozes."""
        return self._get_api_list("/unibox/snoozes", model=Snooze, options=options)

    async def snooze(
        self,
        *,
        thread_id: str,
        snoozed_until: str,
        options: RequestOptions | None = None,
    ) -> Snooze:
        """Hide a thread from the inbox until *snoozed_until* (RFC 3339).

        Snoozing an already-snoozed thread moves the wake time rather than
        creating a second snooze.
        """
        return await self._post(
            "/unibox/snooze",
            cast_to=Snooze,
            body={"thread_id": thread_id, "snoozed_until": snoozed_until},
            options=options,
        )

    async def unsnooze(
        self, *, thread_id: str, options: RequestOptions | None = None
    ) -> SnoozeDeleted:
        """Un-snooze a thread. Succeeds even if it was not snoozed."""
        return await self._delete(
            "/unibox/snooze",
            cast_to=SnoozeDeleted,
            query={"thread_id": thread_id},
            options=options,
        )

    # -- scheduled sends -----------------------------------------------------
    def list_scheduled(
        self,
        *,
        thread_id: NotGivenOr[str] = NOT_GIVEN,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[ScheduledSend]:
        """List pending scheduled sends, optionally scoped to one thread."""
        return self._get_api_list(
            "/unibox/scheduled",
            model=ScheduledSend,
            query={"thread_id": thread_id},
            options=options,
        )

    async def cancel_scheduled(
        self, task_id: str, *, options: RequestOptions | None = None
    ) -> ScheduledSendCancelled:
        """Cancel a pending scheduled send."""
        return await self._delete(
            f"/unibox/scheduled/{task_id}",
            cast_to=ScheduledSendCancelled,
            options=options,
        )
