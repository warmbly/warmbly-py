"""The ``outreach`` resource: organization-wide sending guardrails.

Maps to the ``/v1/outreach/settings`` routes. These settings are what turn a
bounce into a suppression, pause a campaign whose complaint rate spikes, decide
how many attempts a send task gets, and choose which preflight checks block a
launch. Campaigns inherit them and can override individual branches through
``client.campaigns.update_advanced()``.

The tree is passed through as plain dictionaries: it is a nested settings
document, and typing every branch would ossify a surface that grows.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .._models import BaseModel
from .._resource import AsyncAPIResource, SyncAPIResource
from .._types import RequestOptions

__all__ = [
    "AsyncOutreach",
    "Outreach",
    "OutreachSettings",
]


class OutreachSettings(BaseModel):
    """The organization's outreach settings.

    Each attribute is one branch of the settings tree: bounce handling, task
    reliability, A/B defaults, reply-intent keywords, send-time optimization,
    preflight checks, the workspace opt-out footer, which dashboard panels
    are shown, and ``external_warmup``: warmup that another service sends
    through the workspace's mailboxes, kept out of the inbox when
    ``hide_warmbly_marked`` is set (mail with a Warmbly warmup marker this
    workspace did not send) or a message carries one of ``tags``.
    """

    bounce_pipeline: dict[str, Any] | None = None
    task_reliability: dict[str, Any] | None = None
    ab_testing: dict[str, Any] | None = None
    reply_intent: dict[str, Any] | None = None
    send_time_optimization: dict[str, Any] | None = None
    preflight: dict[str, Any] | None = None
    unsubscribe: dict[str, Any] | None = None
    dashboard: dict[str, Any] | None = None
    external_warmup: dict[str, Any] | None = None
    custom: dict[str, Any] | None = None


class Outreach(SyncAPIResource):
    """Synchronous ``outreach`` resource."""

    def settings(self, *, options: RequestOptions | None = None) -> OutreachSettings:
        """Read the organization's outreach settings."""
        return self._get(
            "/outreach/settings", cast_to=OutreachSettings, options=options
        )

    def update_settings(
        self,
        *,
        settings: Mapping[str, Any],
        options: RequestOptions | None = None,
    ) -> None:
        """Update the organization's outreach settings.

        The server merges *settings* into the saved settings: nested objects
        merge, omitted fields keep their values and arrays replace the
        matching list, so ``{"inbox_tagging": {"hold_on_not_now": True}}``
        changes one option. A full tree read from :meth:`settings` works too.
        An unknown setting or a ``None`` scalar is refused with ``400`` and
        nothing is saved. Requires the ``write_campaigns`` scope.

        Args:
            settings: The settings to change. The ``unsubscribe`` branch is the
                workspace default for the opt-out appended after the signature
                of every campaign email (``mode`` of ``text``, ``link`` or
                ``off``, plus the copy); a campaign's own ``unsubscribe_mode``
                overrides it.
        """
        return self._patch(
            "/outreach/settings",
            cast_to=type(None),
            body={"settings": dict(settings)},
            options=options,
        )


class AsyncOutreach(AsyncAPIResource):
    """Asynchronous ``outreach`` resource."""

    async def settings(
        self, *, options: RequestOptions | None = None
    ) -> OutreachSettings:
        """Read the organization's outreach settings."""
        return await self._get(
            "/outreach/settings", cast_to=OutreachSettings, options=options
        )

    async def update_settings(
        self,
        *,
        settings: Mapping[str, Any],
        options: RequestOptions | None = None,
    ) -> None:
        """Update the organization's outreach settings.

        The server merges *settings* into the saved settings: nested objects
        merge, omitted fields keep their values and arrays replace the
        matching list, so ``{"inbox_tagging": {"hold_on_not_now": True}}``
        changes one option. A full tree read from :meth:`settings` works too.
        An unknown setting or a ``None`` scalar is refused with ``400`` and
        nothing is saved. Requires the ``write_campaigns`` scope.

        Args:
            settings: The settings to change. The ``unsubscribe`` branch is the
                workspace default for the opt-out appended after the signature
                of every campaign email (``mode`` of ``text``, ``link`` or
                ``off``, plus the copy); a campaign's own ``unsubscribe_mode``
                overrides it.
        """
        return await self._patch(
            "/outreach/settings",
            cast_to=type(None),
            body={"settings": dict(settings)},
            options=options,
        )
