"""Event-name constants and the gateway dispatch registry.

:class:`GatewayEvent` collects the realtime event names from the gateway's
event catalog as constants so callers can avoid stringly-typed handler keys.

:class:`EventDispatcher` is the registry behind the ``on``/``on_event``
decorators and ``wait_for``. Handlers are stored in plain ``dict`` maps keyed
either by ``(topic, event)`` (exact) or by ``event`` alone (any topic). The
dispatcher itself performs no I/O and schedules nothing. The connection layer
calls :meth:`EventDispatcher.handlers_for` and runs each handler as its own
task so a single misbehaving handler cannot stall the receive loop.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Awaitable, Callable, Iterable
from typing import Any

__all__ = [
    "EVENT_PERMISSIONS",
    "EventDispatcher",
    "EventKey",
    "GatewayEvent",
    "Handler",
    "intent_matches",
    "normalize_event_type",
]

#: A user event handler. Receives the topic and the event payload.
Handler = Callable[[str, dict[str, Any]], Awaitable[None]]

#: A registry key: either ``(topic, event)`` for an exact match or a bare
#: ``event`` string for an any-topic match.
EventKey = tuple[str, str] | str


class GatewayEvent:
    """Realtime event-name constants from the gateway event catalog.

    These mirror the server's event names verbatim. Unknown events are still
    delivered to ``on_event`` handlers and ``wait_for``, so a server that adds
    an event never needs an SDK upgrade to be observable.

    An ``org:*`` subscription can narrow delivery with ``intents``: the server
    upper-cases the event name, replaces separators with ``_``, and keeps the
    event if any intent token is a substring. ``intents=["CAMPAIGN"]`` therefore
    matches every ``CAMPAIGN_*`` event.
    """

    # Campaign lifecycle.
    CAMPAIGN_CREATED = "CAMPAIGN_CREATED"
    CAMPAIGN_UPDATED = "CAMPAIGN_UPDATED"
    CAMPAIGN_DELETED = "CAMPAIGN_DELETED"
    CAMPAIGN_STARTED = "CAMPAIGN_STARTED"
    CAMPAIGN_PAUSED = "CAMPAIGN_PAUSED"
    CAMPAIGN_COMPLETED = "CAMPAIGN_COMPLETED"
    #: A continuous campaign ran out of leads and is waiting for more.
    CAMPAIGN_IDLE = "CAMPAIGN_IDLE"

    # Task lifecycle.
    TASK_CREATED = "TASK_CREATED"
    TASK_STARTED = "TASK_STARTED"
    TASK_PROGRESS = "TASK_PROGRESS"
    TASK_COMPLETED = "TASK_COMPLETED"
    TASK_FAILED = "TASK_FAILED"

    # Email / sending events.
    EMAIL_SENT = "EMAIL_SENT"
    EMAIL_FAILED = "EMAIL_FAILED"
    EMAIL_OPENED = "EMAIL_OPENED"
    EMAIL_CLICKED = "EMAIL_CLICKED"
    EMAIL_REPLIED = "EMAIL_REPLIED"
    #: A bounce or complaint was recorded against a campaign send after it went
    #: out. Carries ``org_id``, ``campaign_id``, ``contact_id``,
    #: ``contact_email`` and ``step_id``. Needs ``view_campaigns``.
    EMAIL_BOUNCED = "EMAIL_BOUNCED"
    EMAIL_RECEIVED = "EMAIL_RECEIVED"
    EMAIL_UPDATED = "EMAIL_UPDATED"
    EMAIL_DELETED = "EMAIL_DELETED"
    #: A direct (non-campaign) email was opened. Gated on ``READ_ANALYTICS``.
    DIRECT_EMAIL_OPENED = "DIRECT_EMAIL_OPENED"
    #: A link in a direct (non-campaign) email was clicked.
    DIRECT_EMAIL_CLICKED = "DIRECT_EMAIL_CLICKED"

    # Contact events.
    CONTACT_CREATED = "CONTACT_CREATED"
    CONTACT_UPDATED = "CONTACT_UPDATED"
    CONTACT_DELETED = "CONTACT_DELETED"
    CONTACTS_RELOAD = "CONTACTS_RELOAD"

    # Hosted forms and website tracking.
    FORM_SUBMISSION_CREATED = "FORM_SUBMISSION_CREATED"
    PAGE_HIT = "PAGE_HIT"

    # Mailbox events.
    ACCOUNT_CONNECTED = "ACCOUNT_CONNECTED"
    ACCOUNT_DISCONNECTED = "ACCOUNT_DISCONNECTED"
    ACCOUNT_ERROR = "ACCOUNT_ERROR"
    ACCOUNT_SYNCED = "ACCOUNT_SYNCED"
    ACCOUNT_HEALTH_CHANGED = "ACCOUNT_HEALTH_CHANGED"
    #: A mailbox's import progress or fair-use hold changed.
    ACCOUNT_SYNC_STATE = "ACCOUNT_SYNC_STATE"
    #: A warmup partner found one of the workspace's warmup emails. ``status``
    #: is ``inbox``, ``tabs``, ``spam``, or ``rescue_moved`` /
    #: ``rescue_already_out`` / ``rescue_gone`` / ``rescue_failed``.
    WARMUP_PLACEMENT = "WARMUP_PLACEMENT"
    #: A workspace mailbox sent or received warmup mail (``email_account_id``).
    WARMUP_ACTIVITY = "WARMUP_ACTIVITY"
    #: A mailbox import moved. Carries ``org_id``, ``import_id`` and ``status``
    #: (``running``, ``completed``, ``cancelled``); refetch the import. Needs
    #: ``manage_emails``.
    MAILBOX_IMPORT_PROGRESS = "MAILBOX_IMPORT_PROGRESS"

    # Inbox placement tests.
    #: A placement test or batch started, got a verdict, or finished. Carries
    #: ``org_id``, ``status`` and ``test_id`` or ``batch_id`` (plus
    #: ``campaign_id`` for a campaign-step test). Needs ``view_analytics``.
    PLACEMENT_TEST_UPDATED = "PLACEMENT_TEST_UPDATED"

    # Background contact import and CRM mirror.
    #: A background contact import moved. Carries ``org_id``, ``import_id`` and
    #: ``status`` (``queued``, ``running``, ``completed``, ``failed``,
    #: ``cancelled``). Needs ``view_contacts``.
    CONTACT_IMPORT_PROGRESS = "CONTACT_IMPORT_PROGRESS"
    #: Mirrored CRM records changed. Carries ``org_id``, ``objects`` (list of
    #: object names) and optionally ``contact_id``.
    CRM_SYNCED = "CRM_SYNCED"

    # Domain and mailbox store.
    #: A store order moved (``charging``, ``processing``, ``completed``,
    #: ``partially_failed``, ``failed``). Carries ``org_id``, ``id`` and
    #: ``status``; refetch with ``client.store.retrieve_order``. Needs
    #: ``manage_emails``.
    STORE_ORDER_UPDATED = "STORE_ORDER_UPDATED"
    #: A purchased or connected domain changed state. Carries ``org_id``,
    #: ``id``, ``status`` and optionally ``order_id``. Needs ``manage_emails``.
    STORE_DOMAIN_UPDATED = "STORE_DOMAIN_UPDATED"
    #: A purchased mailbox changed state. Carries ``org_id``, ``id``,
    #: ``status`` and optionally ``order_id``, ``domain_id``,
    #: ``email_account_id`` and ``connect_state``. Needs ``manage_emails``.
    STORE_MAILBOX_UPDATED = "STORE_MAILBOX_UPDATED"

    # Social accounts. Each carries ``org_id`` and, as they apply,
    # ``channel``, ``account_id``, ``session_id``, ``conversation_id``,
    # ``import_id``, ``campaign_id``, ``contact_id``, ``action_type``,
    # ``status`` and ``direction``; refetch through ``client.social``.
    #: A social account changed. Needs ``manage_emails``.
    SOCIAL_ACCOUNT_UPDATED = "SOCIAL_ACCOUNT_UPDATED"
    #: A connect session moved (``session_id``, ``status``). Needs
    #: ``manage_emails``.
    SOCIAL_CONNECTION_UPDATED = "SOCIAL_CONNECTION_UPDATED"
    #: A social conversation gained a message (``conversation_id``,
    #: ``direction``). Needs ``access_unibox``.
    SOCIAL_MESSAGE = "SOCIAL_MESSAGE"
    #: A linked GraphKit workspace changed. Needs ``manage_emails``.
    SOCIAL_LINK_UPDATED = "SOCIAL_LINK_UPDATED"
    #: A LinkedIn import that finds work emails moved (``import_id``,
    #: ``status``: ``queued``, ``running``, ``done``, ``failed``). Needs
    #: ``view_contacts``.
    SOCIAL_IMPORT_UPDATED = "SOCIAL_IMPORT_UPDATED"
    #: A campaign's social step changed state (``campaign_id``,
    #: ``contact_id``, ``action_type``, ``status``). Needs ``view_campaigns``.
    SOCIAL_ACTION_UPDATED = "SOCIAL_ACTION_UPDATED"

    # Bulk-operation events.
    BULK_STARTED = "BULK_STARTED"
    BULK_PROGRESS = "BULK_PROGRESS"
    BULK_COMPLETED = "BULK_COMPLETED"
    BULK_FAILED = "BULK_FAILED"

    # Automation events.
    AUTOMATION_CREATED = "AUTOMATION_CREATED"
    AUTOMATION_UPDATED = "AUTOMATION_UPDATED"
    AUTOMATION_DELETED = "AUTOMATION_DELETED"
    AUTOMATION_RUN = "AUTOMATION_RUN"

    # Meetings.
    MEETING_BOOKED = "MEETING_BOOKED"
    MEETING_RESCHEDULED = "MEETING_RESCHEDULED"
    MEETING_CANCELED = "MEETING_CANCELED"

    # AI.
    AI_RESEARCH_PROGRESS = "AI_RESEARCH_PROGRESS"
    AI_DRAFT_READY = "AI_DRAFT_READY"

    # Billing / audit / notifications.
    BILLING_CREDITS_LOW = "BILLING_CREDITS_LOW"
    BILLING_CREDITS_CHANGED = "BILLING_CREDITS_CHANGED"
    AUDIT_CREATED = "AUDIT_CREATED"
    NOTIFICATION_CREATED = "NOTIFICATION_CREATED"

    # Developer-fired custom events, plus generic severity signals.
    CUSTOM_EVENT = "CUSTOM_EVENT"
    ERROR = "ERROR"
    WARNING = "WARNING"

    PRESENCE_POLICY_UPDATED = "PRESENCE_POLICY_UPDATED"

    # Presence / lifecycle / control frames surfaced to handlers.
    PRESENCE_STATE = "presence_state"
    PRESENCE_DIFF = "presence_diff"
    RATE_LIMITED = "rate_limited"
    RESUMED = "resumed"
    RESUME_FAILED = "resume_failed"


#: Server-side permission needed to receive an event family on ``org:*``.
#: Informational: the server enforces it, and a missing permission means the
#: event is simply never delivered.
EVENT_PERMISSIONS: dict[str, str] = {
    GatewayEvent.AI_DRAFT_READY: "access_unibox",
    GatewayEvent.EMAIL_RECEIVED: "access_unibox",
    GatewayEvent.EMAIL_UPDATED: "access_unibox",
    GatewayEvent.EMAIL_DELETED: "access_unibox",
    GatewayEvent.PLACEMENT_TEST_UPDATED: "view_analytics",
    GatewayEvent.DIRECT_EMAIL_OPENED: "view_analytics",
    GatewayEvent.DIRECT_EMAIL_CLICKED: "view_analytics",
    GatewayEvent.MAILBOX_IMPORT_PROGRESS: "manage_emails",
    GatewayEvent.WARMUP_PLACEMENT: "manage_emails",
    GatewayEvent.WARMUP_ACTIVITY: "manage_emails",
    GatewayEvent.CONTACT_IMPORT_PROGRESS: "view_contacts",
    GatewayEvent.EMAIL_BOUNCED: "view_campaigns",
    GatewayEvent.STORE_ORDER_UPDATED: "manage_emails",
    GatewayEvent.STORE_DOMAIN_UPDATED: "manage_emails",
    GatewayEvent.STORE_MAILBOX_UPDATED: "manage_emails",
    GatewayEvent.SOCIAL_ACCOUNT_UPDATED: "manage_emails",
    GatewayEvent.SOCIAL_CONNECTION_UPDATED: "manage_emails",
    GatewayEvent.SOCIAL_LINK_UPDATED: "manage_emails",
    GatewayEvent.SOCIAL_MESSAGE: "access_unibox",
    GatewayEvent.SOCIAL_IMPORT_UPDATED: "view_contacts",
    GatewayEvent.SOCIAL_ACTION_UPDATED: "view_campaigns",
}

_INTENT_SEPARATORS = re.compile(r"[.:\s-]+")


def normalize_event_type(value: str) -> str:
    """Normalize an event name the way the gateway does for intent matching.

    Already-canonical names (``A-Z``, ``0-9``, ``_``) pass through unchanged;
    anything else is upper-cased with ``.``, ``:``, whitespace and ``-`` runs
    replaced by a single ``_``.
    """
    if re.fullmatch(r"[A-Z0-9_]*", value):
        return value
    return _INTENT_SEPARATORS.sub("_", value.upper())


def intent_matches(event_type: str, intents: Iterable[str] | None) -> bool:
    """Whether *event_type* passes an ``org:*`` intent filter.

    No intents (``None`` or empty) forwards everything; otherwise the event
    passes when its normalized name contains any normalized intent token.
    Never raises for unknown event names.
    """
    tokens = [normalize_event_type(str(i)) for i in intents or ()]
    if not tokens:
        return True
    name = normalize_event_type(event_type)
    return any(t in name for t in tokens)


class _Waiter:
    """An internal one-shot waiter created by :meth:`EventDispatcher.wait_for`."""

    __slots__ = ("check", "event", "future")

    def __init__(
        self,
        event: str | None,
        check: Callable[[str, dict[str, Any]], bool] | None,
        future: asyncio.Future[dict[str, Any]],
    ) -> None:
        self.event = event
        self.check = check
        self.future = future


class EventDispatcher:
    """In-memory registry of event handlers and one-shot waiters."""

    def __init__(self) -> None:
        self._exact: dict[tuple[str, str], list[Handler]] = {}
        self._any_topic: dict[str, list[Handler]] = {}
        self._waiters: list[_Waiter] = []

    def register(self, key: EventKey, handler: Handler) -> Handler:
        """Register *handler* under *key*.

        Args:
            key: Either a ``(topic, event)`` tuple for an exact match or a bare
                ``event`` string to match that event on any topic.
            handler: The coroutine function to invoke.

        Returns:
            The handler unchanged, so this can be used as a decorator.
        """
        if isinstance(key, tuple):
            self._exact.setdefault(key, []).append(handler)
        else:
            self._any_topic.setdefault(key, []).append(handler)
        return handler

    def unregister(self, key: EventKey, handler: Handler) -> None:
        """Remove a previously registered *handler* for *key* (no error if absent)."""
        bucket = (
            self._exact.get(key) if isinstance(key, tuple) else self._any_topic.get(key)
        )
        if bucket and handler in bucket:
            bucket.remove(handler)

    def handlers_for(self, topic: str, event: str) -> list[Handler]:
        """Return every handler that should run for ``(topic, event)``."""
        result: list[Handler] = []
        result.extend(self._exact.get((topic, event), ()))
        result.extend(self._any_topic.get(event, ()))
        return result

    def wait_for(
        self,
        event: str | None,
        *,
        check: Callable[[str, dict[str, Any]], bool] | None = None,
    ) -> asyncio.Future[dict[str, Any]]:
        """Create a one-shot future resolved by the next matching event.

        Args:
            event: The event name to wait for, or ``None`` to match any event
                (use *check* to narrow).
            check: An optional predicate ``(topic, payload) -> bool`` that must
                return ``True`` for the event to satisfy the wait.

        Returns:
            A future resolving to the matching event's payload.
        """
        future: asyncio.Future[dict[str, Any]] = (
            asyncio.get_running_loop().create_future()
        )
        self._waiters.append(_Waiter(event, check, future))
        return future

    def resolve_waiters(self, topic: str, event: str, payload: dict[str, Any]) -> None:
        """Resolve and drop any one-shot waiters matching ``(topic, event)``."""
        if not self._waiters:
            return
        survivors: list[_Waiter] = []
        for waiter in self._waiters:
            if waiter.future.done():
                continue
            matches_event = waiter.event is None or waiter.event == event
            passes_check = waiter.check is None or waiter.check(topic, payload)
            if matches_event and passes_check:
                waiter.future.set_result(payload)
            else:
                survivors.append(waiter)
        self._waiters = survivors

    def fail_waiters(self, exc: BaseException) -> None:
        """Fail every pending waiter with *exc* (used on fatal disconnect)."""
        for waiter in self._waiters:
            if not waiter.future.done():
                waiter.future.set_exception(exc)
        self._waiters = []
