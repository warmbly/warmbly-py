"""The top-level :class:`Warmbly` and :class:`AsyncWarmbly` clients.

A single client object owns all configuration and a shared connection pool, and
exposes each API resource group as a lazily-instantiated attribute
(``client.api_keys``, ``client.campaigns``, ...). Swap ``Warmbly`` for
``AsyncWarmbly`` and ``await`` the methods for the async variant.

The clients cover the API-key- and OAuth-reachable surface. Routes that require
a browser session — organization governance, billing, mailbox onboarding, the
OAuth consent flow — are deliberately absent, because a long-lived credential
cannot call them.
"""

from __future__ import annotations

import os
from functools import cached_property

import httpx

from ._base_client import (
    DEFAULT_MAX_RETRIES,
    DEFAULT_TIMEOUT,
    AsyncAPIClient,
    SyncAPIClient,
)
from ._exceptions import WarmblyError
from ._types import Timeout
from .resources import (
    Advisor,
    Agency,
    AISkills,
    AITools,
    Analytics,
    ApiKeys,
    Apollo,
    AsyncAdvisor,
    AsyncAgency,
    AsyncAISkills,
    AsyncAITools,
    AsyncAnalytics,
    AsyncApiKeys,
    AsyncApollo,
    AsyncAuditLogs,
    AsyncAutomations,
    AsyncCampaigns,
    AsyncCategories,
    AsyncContacts,
    AsyncCrm,
    AsyncDeliverability,
    AsyncEmailImages,
    AsyncEmails,
    AsyncFolders,
    AsyncForms,
    AsyncGeneration,
    AsyncIntegrations,
    AsyncLeads,
    AsyncLeadSync,
    AsyncMe,
    AsyncMeetings,
    AsyncMembers,
    AsyncMigrations,
    AsyncOAuthApplications,
    AsyncOutreach,
    AsyncPlacement,
    AsyncPlans,
    AsyncReports,
    AsyncSalesforce,
    AsyncSegments,
    AsyncSocial,
    AsyncStore,
    AsyncSuppressions,
    AsyncTags,
    AsyncTasks,
    AsyncTeams,
    AsyncTemplates,
    AsyncTimezones,
    AsyncUnibox,
    AsyncWarmupRouting,
    AsyncWebhooks,
    AuditLogs,
    Automations,
    Campaigns,
    Categories,
    Contacts,
    Crm,
    Deliverability,
    EmailImages,
    Emails,
    Folders,
    Forms,
    Generation,
    Integrations,
    Leads,
    LeadSync,
    Me,
    Meetings,
    Members,
    Migrations,
    OAuthApplications,
    Outreach,
    Placement,
    Plans,
    Reports,
    Salesforce,
    Segments,
    Social,
    Store,
    Suppressions,
    Tags,
    Tasks,
    Teams,
    Templates,
    Timezones,
    Unibox,
    WarmupRouting,
    Webhooks,
)

__all__ = ["PRODUCTION_BASE_URL", "AsyncWarmbly", "Warmbly"]

PRODUCTION_BASE_URL = "https://api.warmbly.com/v1"


def _resolve_api_key(api_key: str | None) -> str:
    if api_key is None:
        api_key = os.environ.get("WARMBLY_API_KEY")
    if not api_key:
        raise WarmblyError(
            "No API key provided. Pass api_key=... or set the WARMBLY_API_KEY "
            "environment variable."
        )
    return api_key


#: The header an agency API key names its client workspace in.
ORGANIZATION_HEADER = "Warmbly-Organization"


def _resolve_organization(organization: str | None) -> str | None:
    return organization or os.environ.get("WARMBLY_ORGANIZATION") or None


def _auth_headers(api_key: str, organization: str | None) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {api_key}"}
    if organization:
        headers[ORGANIZATION_HEADER] = organization
    return headers


def _resolve_base_url(base_url: str | None) -> str:
    return base_url or os.environ.get("WARMBLY_BASE_URL", PRODUCTION_BASE_URL)


class Warmbly(SyncAPIClient):
    """Synchronous Warmbly API client.

    Args:
        api_key: A Warmbly API key (``wmbly_...``), an agency API key
            (``wmagency_...``) or an OAuth2 access token (``wmat_...``). Falls
            back to the ``WARMBLY_API_KEY`` env var.
        organization: The client workspace an agency API key acts in, sent as
            the ``Warmbly-Organization`` header on every request. Workspace
            routes refuse an agency key without it
            (``agency_key_organization_required``); the ``agency`` resource
            does not need it. Falls back to the ``WARMBLY_ORGANIZATION`` env
            var. Leave unset for workspace keys and OAuth tokens. Override per
            call with ``options={"headers": {"Warmbly-Organization": ...}}``.
        base_url: API base URL. Falls back to ``WARMBLY_BASE_URL`` then the
            production endpoint.
        timeout: Per-request timeout in seconds or an :class:`httpx.Timeout`.
        max_retries: Number of automatic retries for transient failures.
        http_client: An optional pre-configured :class:`httpx.Client`.
    """

    api_key: str
    organization: str | None

    def __init__(
        self,
        *,
        api_key: str | None = None,
        organization: str | None = None,
        base_url: str | None = None,
        timeout: float | Timeout | None = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.api_key = _resolve_api_key(api_key)
        self.organization = _resolve_organization(organization)
        super().__init__(
            base_url=_resolve_base_url(base_url),
            timeout=timeout,
            max_retries=max_retries,
            http_client=http_client,
        )

    @property
    def auth_headers(self) -> dict[str, str]:
        return _auth_headers(self.api_key, self.organization)

    @cached_property
    def me(self) -> Me:
        return Me(self)

    @cached_property
    def api_keys(self) -> ApiKeys:
        return ApiKeys(self)

    @cached_property
    def oauth_applications(self) -> OAuthApplications:
        return OAuthApplications(self)

    @cached_property
    def campaigns(self) -> Campaigns:
        return Campaigns(self)

    @cached_property
    def emails(self) -> Emails:
        return Emails(self)

    @cached_property
    def contacts(self) -> Contacts:
        return Contacts(self)

    @cached_property
    def webhooks(self) -> Webhooks:
        return Webhooks(self)

    @cached_property
    def analytics(self) -> Analytics:
        return Analytics(self)

    @cached_property
    def integrations(self) -> Integrations:
        return Integrations(self)

    @cached_property
    def automations(self) -> Automations:
        return Automations(self)

    @cached_property
    def templates(self) -> Templates:
        return Templates(self)

    @cached_property
    def crm(self) -> Crm:
        return Crm(self)

    @cached_property
    def teams(self) -> Teams:
        return Teams(self)

    @cached_property
    def members(self) -> Members:
        return Members(self)

    @cached_property
    def meetings(self) -> Meetings:
        return Meetings(self)

    @cached_property
    def placement(self) -> Placement:
        return Placement(self)

    @cached_property
    def plans(self) -> Plans:
        return Plans(self)

    @cached_property
    def timezones(self) -> Timezones:
        return Timezones(self)

    @cached_property
    def unibox(self) -> Unibox:
        return Unibox(self)

    @cached_property
    def advisor(self) -> Advisor:
        return Advisor(self)

    @cached_property
    def ai_skills(self) -> AISkills:
        return AISkills(self)

    @cached_property
    def generation(self) -> Generation:
        return Generation(self)

    @cached_property
    def audit_logs(self) -> AuditLogs:
        return AuditLogs(self)

    @cached_property
    def outreach(self) -> Outreach:
        return Outreach(self)

    @cached_property
    def deliverability(self) -> Deliverability:
        return Deliverability(self)

    @cached_property
    def tasks(self) -> Tasks:
        return Tasks(self)

    @cached_property
    def lead_sync(self) -> LeadSync:
        return LeadSync(self)

    @cached_property
    def warmup_routing(self) -> WarmupRouting:
        return WarmupRouting(self)

    @cached_property
    def folders(self) -> Folders:
        return Folders(self)

    @cached_property
    def tags(self) -> Tags:
        return Tags(self)

    @cached_property
    def categories(self) -> Categories:
        return Categories(self)

    @cached_property
    def segments(self) -> Segments:
        return Segments(self)

    @cached_property
    def forms(self) -> Forms:
        return Forms(self)

    @cached_property
    def suppressions(self) -> Suppressions:
        return Suppressions(self)

    @cached_property
    def store(self) -> Store:
        return Store(self)

    @cached_property
    def social(self) -> Social:
        return Social(self)

    @cached_property
    def migrations(self) -> Migrations:
        return Migrations(self)

    @cached_property
    def reports(self) -> Reports:
        return Reports(self)

    @cached_property
    def agency(self) -> Agency:
        return Agency(self)

    @cached_property
    def apollo(self) -> Apollo:
        return Apollo(self)

    @cached_property
    def salesforce(self) -> Salesforce:
        return Salesforce(self)

    @cached_property
    def leads(self) -> Leads:
        return Leads(self)

    @cached_property
    def email_images(self) -> EmailImages:
        return EmailImages(self)

    @cached_property
    def ai_tools(self) -> AITools:
        return AITools(self)


class AsyncWarmbly(AsyncAPIClient):
    """Asynchronous Warmbly API client.

    Mirrors :class:`Warmbly`; every resource method is a coroutine. Remember to
    ``await client.close()`` (or use ``async with AsyncWarmbly(...) as client``).
    """

    api_key: str
    organization: str | None

    def __init__(
        self,
        *,
        api_key: str | None = None,
        organization: str | None = None,
        base_url: str | None = None,
        timeout: float | Timeout | None = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.api_key = _resolve_api_key(api_key)
        self.organization = _resolve_organization(organization)
        super().__init__(
            base_url=_resolve_base_url(base_url),
            timeout=timeout,
            max_retries=max_retries,
            http_client=http_client,
        )

    @property
    def auth_headers(self) -> dict[str, str]:
        return _auth_headers(self.api_key, self.organization)

    @cached_property
    def me(self) -> AsyncMe:
        return AsyncMe(self)

    @cached_property
    def api_keys(self) -> AsyncApiKeys:
        return AsyncApiKeys(self)

    @cached_property
    def oauth_applications(self) -> AsyncOAuthApplications:
        return AsyncOAuthApplications(self)

    @cached_property
    def campaigns(self) -> AsyncCampaigns:
        return AsyncCampaigns(self)

    @cached_property
    def emails(self) -> AsyncEmails:
        return AsyncEmails(self)

    @cached_property
    def contacts(self) -> AsyncContacts:
        return AsyncContacts(self)

    @cached_property
    def webhooks(self) -> AsyncWebhooks:
        return AsyncWebhooks(self)

    @cached_property
    def analytics(self) -> AsyncAnalytics:
        return AsyncAnalytics(self)

    @cached_property
    def integrations(self) -> AsyncIntegrations:
        return AsyncIntegrations(self)

    @cached_property
    def automations(self) -> AsyncAutomations:
        return AsyncAutomations(self)

    @cached_property
    def templates(self) -> AsyncTemplates:
        return AsyncTemplates(self)

    @cached_property
    def crm(self) -> AsyncCrm:
        return AsyncCrm(self)

    @cached_property
    def teams(self) -> AsyncTeams:
        return AsyncTeams(self)

    @cached_property
    def members(self) -> AsyncMembers:
        return AsyncMembers(self)

    @cached_property
    def meetings(self) -> AsyncMeetings:
        return AsyncMeetings(self)

    @cached_property
    def placement(self) -> AsyncPlacement:
        return AsyncPlacement(self)

    @cached_property
    def plans(self) -> AsyncPlans:
        return AsyncPlans(self)

    @cached_property
    def timezones(self) -> AsyncTimezones:
        return AsyncTimezones(self)

    @cached_property
    def unibox(self) -> AsyncUnibox:
        return AsyncUnibox(self)

    @cached_property
    def advisor(self) -> AsyncAdvisor:
        return AsyncAdvisor(self)

    @cached_property
    def ai_skills(self) -> AsyncAISkills:
        return AsyncAISkills(self)

    @cached_property
    def generation(self) -> AsyncGeneration:
        return AsyncGeneration(self)

    @cached_property
    def audit_logs(self) -> AsyncAuditLogs:
        return AsyncAuditLogs(self)

    @cached_property
    def outreach(self) -> AsyncOutreach:
        return AsyncOutreach(self)

    @cached_property
    def deliverability(self) -> AsyncDeliverability:
        return AsyncDeliverability(self)

    @cached_property
    def tasks(self) -> AsyncTasks:
        return AsyncTasks(self)

    @cached_property
    def lead_sync(self) -> AsyncLeadSync:
        return AsyncLeadSync(self)

    @cached_property
    def warmup_routing(self) -> AsyncWarmupRouting:
        return AsyncWarmupRouting(self)

    @cached_property
    def folders(self) -> AsyncFolders:
        return AsyncFolders(self)

    @cached_property
    def tags(self) -> AsyncTags:
        return AsyncTags(self)

    @cached_property
    def categories(self) -> AsyncCategories:
        return AsyncCategories(self)

    @cached_property
    def segments(self) -> AsyncSegments:
        return AsyncSegments(self)

    @cached_property
    def forms(self) -> AsyncForms:
        return AsyncForms(self)

    @cached_property
    def suppressions(self) -> AsyncSuppressions:
        return AsyncSuppressions(self)

    @cached_property
    def store(self) -> AsyncStore:
        return AsyncStore(self)

    @cached_property
    def social(self) -> AsyncSocial:
        return AsyncSocial(self)

    @cached_property
    def migrations(self) -> AsyncMigrations:
        return AsyncMigrations(self)

    @cached_property
    def reports(self) -> AsyncReports:
        return AsyncReports(self)

    @cached_property
    def agency(self) -> AsyncAgency:
        return AsyncAgency(self)

    @cached_property
    def apollo(self) -> AsyncApollo:
        return AsyncApollo(self)

    @cached_property
    def salesforce(self) -> AsyncSalesforce:
        return AsyncSalesforce(self)

    @cached_property
    def leads(self) -> AsyncLeads:
        return AsyncLeads(self)

    @cached_property
    def email_images(self) -> AsyncEmailImages:
        return AsyncEmailImages(self)

    @cached_property
    def ai_tools(self) -> AsyncAITools:
        return AsyncAITools(self)
