"""Tests for mailbox imports, grants, sending domains and inbox vendors on ``emails``."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
import respx

from warmbly import AsyncWarmbly, Warmbly
from warmbly.resources.emails import (
    BulkMailboxResponse,
    DomainRedirect,
    DomainSetupResults,
    DomainTrackingResult,
    GoogleGrantStart,
    GraphKitConnection,
    GraphKitPreparedLink,
    MailboxGrant,
    MailboxGrantConfig,
    MailboxImport,
    MailboxImportPreview,
    MailboxImportRow,
    MailboxSignin,
    MicrosoftConsentLink,
    RedirectWebsite,
    SigninMigrations,
    TrackingSuggestion,
    VendorConnection,
    VendorDomainLink,
    VendorMailboxPage,
    VendorReconnect,
)

BASE_URL = "https://api.warmbly.com/v1"
EMAIL_ID = "11111111-1111-1111-1111-111111111111"
IMPORT_ID = "22222222-2222-2222-2222-222222222222"
GRANT_ID = "33333333-3333-3333-3333-333333333333"
VENDOR_ID = "44444444-4444-4444-4444-444444444444"
USER_ID = "55555555-5555-5555-5555-555555555555"
WORKSPACE_ID = "66666666-6666-6666-6666-666666666666"
NOW = "2026-12-01T10:00:00Z"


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


# -- payloads built from the Go structs ---------------------------------------

ENDPOINT = {"host": "smtp.example.com", "port": 587, "security": "starttls"}
VENDOR_DOMAIN = {
    "vendor": "inboxkit",
    "connection_id": VENDOR_ID,
    "forwarding": "https://example.com",
    "can_forward": True,
    "can_unforward": False,
    "forwarding_reviewed": True,
    "can_dns": True,
    "dns_types": ["CNAME", "TXT"],
}
DNS_RECORD = {
    "purpose": "redirect",
    "type": "A",
    "name": "example.com",
    "value": "203.0.113.7",
    "ok": True,
    "optional": False,
}
REDIRECT = {
    "id": "77777777-7777-7777-7777-777777777777",
    "domain": "example.com",
    "target_url": "https://example.org",
    "include_www": True,
    "verified": True,
    "verified_at": NOW,
    "last_checked_at": NOW,
    "created_at": NOW,
    "records": [DNS_RECORD],
    "served_by": "instance",
    "serve_host": "track.example.com",
    "reach": {"status": "ok", "hint": "settling", "detail": "ok", "checked_at": NOW},
    "target_active": True,
    "website": {"domain": "example.org", "verified": False, "record": DNS_RECORD},
}
TRACKING_SUGGESTION = {
    "host": "track.example.com",
    "status": "suggested",
    "cname_target": "t.warmbly.com",
    "vendor_domain": VENDOR_DOMAIN,
}
ALLOWANCE = {"used": 3, "allowance": 10, "remaining": 7, "basis": "plan"}
PREVIEW = {
    "format": "csv",
    "has_header": True,
    "vendor": {"id": "inboxkit", "label": "InboxKit"},
    "columns": [
        {
            "index": 0,
            "header": "Email",
            "samples": ["a@example.com"],
            "secret": False,
            "field": "email",
            "source": "header",
            "confidence": 0.98,
        }
    ],
    "mapping": {"0": "email", "1": "password"},
    "saved_mapping": False,
    "summary": {
        "total": 2,
        "ready": 1,
        "needs_signin": 0,
        "invalid": 1,
        "existing": 0,
        "duplicate": 0,
    },
    "rows": [
        {
            "line": 2,
            "email": "a@example.com",
            "name": "A",
            "mail_host": "google",
            "auth_method": "password",
            "status": "ready",
            "smtp": ENDPOINT,
            "imap": {"host": "imap.example.com", "port": 993, "security": "tls"},
        }
    ],
    "domains": [
        {
            "domain": "example.com",
            "mail_host": "google",
            "label": "Google Workspace",
            "source": "mx",
            "rows": 2,
            "password_auth": "app_password",
            "app_password_url": "https://myaccount.google.com/apppasswords",
            "smtp": ENDPOINT,
            "auth": {"state": "pass", "spf": True, "dkim": True, "dmarc": False},
            "tracking": TRACKING_SUGGESTION,
            "redirect": REDIRECT,
            "vendor_domain": VENDOR_DOMAIN,
        }
    ],
    "issues": [
        {
            "cause": "missing_password",
            "title": "No password",
            "fix": "Add a password column.",
            "count": 1,
            "lines": [3],
        }
    ],
    "allowance": ALLOWANCE,
    "max_rows": 5000,
}
IMPORT = {
    "id": IMPORT_ID,
    "created_by": USER_ID,
    "status": "running",
    "source": "file",
    "filename": "boxes.csv",
    "vendor": "inboxkit",
    "on_existing": "update",
    "created_at": NOW,
    "updated_at": NOW,
    "credentials_expire_at": NOW,
    "total": 2,
    "counts": {
        "queued": 1,
        "running": 0,
        "connected": 1,
        "updated": 0,
        "skipped": 0,
        "failed": 0,
        "needs_signin": 0,
        "cancelled": 0,
    },
    "causes": [
        {
            "cause": "auth_failed",
            "title": "Wrong password",
            "fix": "Fix it.",
            "count": 1,
            "retryable": True,
            "google": True,
        }
    ],
    "authorizing": {"google": 1},
}
ROW = {
    "line": 2,
    "email": "a@example.com",
    "name": "A",
    "mail_host": "google",
    "status": "failed",
    "code": "smtp_auth_failed",
    "cause": "auth_failed",
    "message": "The server refused the password.",
    "email_account_id": EMAIL_ID,
    "retryable": True,
    "fields": None,
    "updated_at": NOW,
}
PAGE = {"next_cursor": "", "has_more": False}
GRANT_CONFIG = {
    "google_enabled": True,
    "google_client_id": "123.apps.googleusercontent.com",
    "google_scopes": ["https://mail.google.com/"],
    "microsoft_enabled": False,
    "google_missing": [],
    "microsoft_missing": ["MICROSOFT_CLIENT_ID"],
    "google_mailbox_client_id": "456",
    "google_new_grants": True,
}
GRANT = {
    "id": GRANT_ID,
    "provider": "google",
    "tenant": "example.com",
    "admin_email": "admin@example.com",
    "domains": ["example.com"],
    "status": "active",
    "verified_at": NOW,
    "created_at": NOW,
    "mailboxes": 4,
    "purchased": False,
}
MIGRATION = {
    "data": [
        {
            "domain": "example.com",
            "kind": "workspace",
            "grant_id": GRANT_ID,
            "mailboxes": [
                {
                    "id": EMAIL_ID,
                    "email": "a@example.com",
                    "name": "A",
                    "status": "active",
                    "vendor_connection_id": VENDOR_ID,
                    "vendor": "inboxkit",
                }
            ],
        }
    ],
    "total": 1,
}
DIRECTORY_USER = {
    "id": "a@example.com",
    "email": "a@example.com",
    "name": "A",
    "enabled": True,
    "connected": True,
    "email_account_id": EMAIL_ID,
    "upgrade": True,
}
SENDING_DOMAIN = {
    "domain": "example.com",
    "mailboxes": 3,
    "mail_hosts": ["google"],
    "auth_state": "pass",
    "auth_spf": True,
    "auth_dkim": True,
    "auth_dmarc": True,
    "tracking_domains": [
        {"host": "track.example.com", "verified": True, "mailboxes": 3}
    ],
    "redirect": REDIRECT,
    "vendors": ["inboxkit"],
    "vendor_connection_ids": [VENDOR_ID],
    "vendor_domain": VENDOR_DOMAIN,
}
BULK_DOMAINS = {
    "data": [
        {
            "domain": "example.com",
            "tracking": {
                "host": "track.example.com",
                "via": "dns",
                "verified": False,
                "mailboxes": 3,
                "cname_target": "t.warmbly.com",
                "note": "The vendor cannot write CNAME records.",
            },
            "redirect": {
                "target_url": "https://example.org",
                "via": "vendor",
                "verified": True,
                "reviewed": True,
            },
        }
    ]
}
TRACKING_RESULT = {
    "tracking": {
        "tracking_domain": "track.example.com",
        "tracking_domain_verified": True,
        "cname_target": "t.warmbly.com",
        "status": "verified",
    },
    "mailboxes": 3,
}
CATALOG_ENTRY = {
    "id": "inboxkit",
    "label": "InboxKit",
    "website": "https://inboxkit.com",
    "key_help_url": "https://inboxkit.com/api",
    "fields": [
        {
            "key": "api_key",
            "label": "API key",
            "secret": True,
            "required": True,
            "help": "Settings, API.",
        }
    ],
    "signs_in": True,
    "link": False,
}
VENDOR = {
    "id": VENDOR_ID,
    "vendor": "inboxkit",
    "label": "Main",
    "status": "active",
    "last_used_at": NOW,
    "created_at": NOW,
    "mailboxes": 12,
    "agency_connection_id": WORKSPACE_ID,
    "graphkit_account": False,
    "auto_add": True,
}
VENDOR_MAILBOXES = {
    "data": [
        {
            "id": "vm_1",
            "email": "a@example.com",
            "name": "A",
            "domain": "example.com",
            "provider": "google",
            "status": "active",
            "workspace": "ws",
            "admin": False,
            "authorizing": False,
            "connected": True,
            "via_connection": True,
            "email_account_id": EMAIL_ID,
            "import_id": IMPORT_ID,
        }
    ],
    "available_non_admin": 11,
    "available_admin": 1,
    "next_offset": 50,
}
RECONNECT = {
    "data": [
        {
            "email_account_id": EMAIL_ID,
            "email": "a@example.com",
            "status": "queued",
            "message": "Waiting for the vendor.",
        }
    ]
}
PREPARED = {
    "session_id": "sess_1",
    "organization_id": USER_ID,
    "workspace_id": WORKSPACE_ID,
    "expires_at": NOW,
}
SIGNIN = {
    "method": "google_signin",
    "full_mail_access": True,
    "personal": False,
    "managed": False,
    "options": {
        "google_signin": {"client_id": "123"},
        "app_password": True,
        "vendor": {"connection_id": VENDOR_ID, "vendor": "inboxkit", "label": "Main"},
        "grant": {"id": GRANT_ID, "domain": "example.com"},
    },
    "auto_switch": True,
    "switch": {
        "status": "done",
        "message": "Switched.",
        "automatic": True,
        "at": NOW,
    },
}
GRAPHKIT = {
    "connected": True,
    "connected_at": NOW,
    "workspace_id": WORKSPACE_ID,
    "workspace_name": "Acme",
    "tools": True,
    "social": True,
    "social_paused": False,
    "mailboxes": True,
    "can_link_social": True,
    "can_link_mailboxes": True,
    "can_connect": True,
    "can_link_social_only": False,
    "social_only": False,
    "social_workspace_name": "Acme social",
    "social_settings_url": "https://graphkit.example/settings",
    "reason": "",
    "connect_url": "https://graphkit.example/connect",
}
BULK = {"succeeded": 1, "failed": 1, "results": [{"id": EMAIL_ID, "ok": True}]}


# -- the cases ----------------------------------------------------------------


@dataclass
class Case:
    name: str
    call: Callable[[Any], Any]
    method: str
    path: str
    response: Any
    status: int = 200
    body: Any = None
    query: dict[str, str] = field(default_factory=dict)
    check: Callable[[Any], None] = lambda r: None
    paginated: bool = False


def _check_import(r: Any) -> None:
    assert isinstance(r, MailboxImport)
    assert r.id == IMPORT_ID
    assert r.created_by == USER_ID
    assert r.credentials_expire_at == NOW
    assert r.counts is not None and r.counts.connected == 1
    assert r.causes[0].retryable is True and r.causes[0].google is True
    assert r.authorizing == {"google": 1}


def _check_grant(r: Any) -> None:
    assert isinstance(r, MailboxGrant)
    assert r.id == GRANT_ID and r.admin_email == "admin@example.com"
    assert r.domains == ["example.com"] and r.mailboxes == 4
    assert r.purchased is False and r.verified_at == NOW


def _check_vendor(r: Any) -> None:
    assert isinstance(r, VendorConnection)
    assert r.id == VENDOR_ID and r.mailboxes == 12 and r.auto_add is True
    assert r.agency_connection_id == WORKSPACE_ID and r.last_used_at == NOW


def _check_redirect(r: Any) -> None:
    assert isinstance(r, DomainRedirect)
    assert r.target_url == "https://example.org" and r.served_by == "instance"
    assert r.records[0].type == "A" and r.records[0].ok is True
    assert r.reach is not None and r.reach.hint == "settling"
    assert r.website is not None and r.website.record is not None
    assert r.serve_host == "track.example.com" and r.target_active is True


def _check_tracking(r: Any) -> None:
    assert isinstance(r, DomainTrackingResult)
    assert r.mailboxes == 3
    assert r.tracking is not None and r.tracking.status == "verified"


def _check_preview(r: Any) -> None:
    assert isinstance(r, MailboxImportPreview)
    assert r.vendor is not None and r.vendor.label == "InboxKit"
    assert r.columns[0].confidence == 0.98 and r.columns[0].field == "email"
    assert r.mapping == {"0": "email", "1": "password"}
    assert r.summary is not None and r.summary.invalid == 1
    row = r.rows[0]
    assert row.auth_method == "password" and row.smtp is not None
    assert row.imap is not None and row.imap.port == 993
    dom = r.domains[0]
    assert dom.password_auth == "app_password"
    assert dom.auth is not None and dom.auth.dmarc is False
    assert dom.tracking is not None and dom.tracking.vendor_domain is not None
    assert dom.tracking.vendor_domain.dns_types == ["CNAME", "TXT"]
    assert dom.redirect is not None and dom.redirect.verified is True
    assert dom.vendor_domain is not None and dom.vendor_domain.can_forward is True
    assert r.issues[0].lines == [3]
    assert r.allowance is not None and r.allowance.remaining == 7
    assert r.max_rows == 5000


def _check_row(r: Any) -> None:
    assert isinstance(r, MailboxImportRow)
    assert r.line == 2 and r.code == "smtp_auth_failed"
    assert r.email_account_id == EMAIL_ID and r.retryable is True
    assert r.fields is None and r.updated_at == NOW


def _check_signin(r: Any) -> None:
    assert isinstance(r, MailboxSignin)
    assert r.method == "google_signin" and r.full_mail_access is True
    assert r.options is not None and r.options.app_password is True
    assert r.options.google_signin is not None
    assert r.options.google_signin.client_id == "123"
    assert r.options.vendor is not None and r.options.vendor.label == "Main"
    assert r.options.grant is not None and r.options.grant.domain == "example.com"
    assert r.switch is not None and r.switch.automatic is True
    assert r.auto_switch is True


def _check_graphkit(r: Any) -> None:
    assert isinstance(r, GraphKitConnection)
    assert r.workspace_id == WORKSPACE_ID and r.workspace_name == "Acme"
    assert r.can_link_mailboxes is True and r.social_paused is False
    assert r.connect_url == "https://graphkit.example/connect"
    assert r.social_settings_url == "https://graphkit.example/settings"


def _check_bulk(r: Any) -> None:
    assert isinstance(r, BulkMailboxResponse)
    assert r.succeeded == 1 and r.results[0].ok is True


def _check_grant_config(r: Any) -> None:
    assert isinstance(r, MailboxGrantConfig)
    assert r.google_scopes == ["https://mail.google.com/"]
    assert r.microsoft_missing == ["MICROSOFT_CLIENT_ID"]
    assert r.google_mailbox_client_id == "456" and r.google_new_grants is True


def _check_migration(r: Any) -> None:
    assert isinstance(r, SigninMigrations)
    assert r.total == 1
    group = r.data[0]
    assert group.kind == "workspace" and group.grant_id == GRANT_ID
    assert group.mailboxes[0].vendor_connection_id == VENDOR_ID


def _check_google_start(r: Any) -> None:
    assert isinstance(r, GoogleGrantStart)
    assert r.method == "dns" and r.txt_name == "_warmbly.example.com"
    assert r.txt_value == "warmbly-verify=abc"


def _check_consent(r: Any) -> None:
    assert isinstance(r, MicrosoftConsentLink)
    assert r.url == "https://login.microsoftonline.com/x" and r.expires_at == NOW
    assert r.consented is False


def _check_bulk_domains(r: Any) -> None:
    assert isinstance(r, DomainSetupResults)
    row = r.data[0]
    assert row.tracking is not None and row.tracking.via == "dns"
    assert row.tracking.cname_target == "t.warmbly.com"
    assert row.redirect is not None and row.redirect.reviewed is True


def _check_suggestion(r: Any) -> None:
    assert isinstance(r, TrackingSuggestion)
    assert r.cname_target == "t.warmbly.com"
    assert r.vendor_domain is not None and r.vendor_domain.can_dns is True


def _check_website(r: Any) -> None:
    assert isinstance(r, RedirectWebsite)
    assert r.domain == "example.org" and r.record is not None
    assert r.record.value == "203.0.113.7"


def _check_vendor_domain(r: Any) -> None:
    assert isinstance(r, VendorDomainLink)
    assert r.connection_id == VENDOR_ID and r.forwarding_reviewed is True


def _check_vendor_mailboxes(r: Any) -> None:
    assert isinstance(r, VendorMailboxPage)
    assert r.available_non_admin == 11 and r.next_offset == 50
    box = r.data[0]
    assert box.via_connection is True and box.import_id == IMPORT_ID
    assert box.email_account_id == EMAIL_ID


def _check_reconnect(r: Any) -> None:
    assert isinstance(r, VendorReconnect)
    assert r.data[0].email_account_id == EMAIL_ID
    assert r.data[0].message == "Waiting for the vendor."


def _check_prepared(r: Any) -> None:
    assert isinstance(r, GraphKitPreparedLink)
    assert r.session_id == "sess_1" and r.workspace_id == WORKSPACE_ID
    assert r.expires_at == NOW


def _check_none(r: Any) -> None:
    assert r is None


IMPORT_OPTIONS = {
    "has_header": True,
    "on_existing": "update",
    "settings": {"tag_ids": ["t1"], "daily_limit": 30, "warmup": True},
}

CASES: list[Case] = [
    Case(
        "bulk_update",
        lambda c: c.emails.bulk_update(
            email_ids=[EMAIL_ID],
            campaign_limit=40,
            warmup=False,
            timezone="UTC",
            external_warmup=True,
        ),
        "POST",
        "/emails/bulk/update",
        BULK,
        body={
            "email_ids": [EMAIL_ID],
            "changes": {
                "campaign_limit": 40,
                "warmup": False,
                "timezone": "UTC",
                "external_warmup": True,
            },
        },
        check=_check_bulk,
    ),
    Case(
        "signin",
        lambda c: c.emails.signin(EMAIL_ID),
        "GET",
        f"/emails/{EMAIL_ID}/signin",
        SIGNIN,
        check=_check_signin,
    ),
    Case(
        "graphkit_connection",
        lambda c: c.emails.graphkit_connection(),
        "GET",
        "/graphkit/connection",
        GRAPHKIT,
        check=_check_graphkit,
    ),
    Case(
        "retrieve_import",
        lambda c: c.emails.retrieve_import(IMPORT_ID),
        "GET",
        f"/emails/imports/{IMPORT_ID}",
        IMPORT,
        check=_check_import,
    ),
    Case(
        "fix_import_row",
        lambda c: c.emails.fix_import_row(
            IMPORT_ID,
            2,
            app_password="abcd efgh",
            smtp={"host": "smtp.example.com", "port": 465},
        ),
        "PATCH",
        f"/emails/imports/{IMPORT_ID}/rows/2",
        ROW,
        body={
            "app_password": "abcd efgh",
            "smtp": {"host": "smtp.example.com", "port": 465},
        },
        check=_check_row,
    ),
    Case(
        "retry_import",
        lambda c: c.emails.retry_import(IMPORT_ID, cause="auth_failed", lines=[2]),
        "POST",
        f"/emails/imports/{IMPORT_ID}/retry",
        IMPORT,
        body={"cause": "auth_failed", "lines": [2]},
        check=_check_import,
    ),
    Case(
        "cancel_import",
        lambda c: c.emails.cancel_import(IMPORT_ID),
        "POST",
        f"/emails/imports/{IMPORT_ID}/cancel",
        IMPORT,
        check=_check_import,
    ),
    Case(
        "dismiss_import",
        lambda c: c.emails.dismiss_import(IMPORT_ID),
        "POST",
        f"/emails/imports/{IMPORT_ID}/dismiss",
        None,
        status=204,
        check=_check_none,
    ),
    Case(
        "grant_config",
        lambda c: c.emails.grant_config(),
        "GET",
        "/emails/grants/config",
        GRANT_CONFIG,
        check=_check_grant_config,
    ),
    Case(
        "signin_migration",
        lambda c: c.emails.signin_migration(),
        "GET",
        "/emails/grants/migration",
        MIGRATION,
        check=_check_migration,
    ),
    Case(
        "start_google_grant",
        lambda c: c.emails.start_google_grant(
            domain="example.com", admin_email="admin@example.com"
        ),
        "POST",
        "/emails/grants/google/start",
        {
            "method": "dns",
            "txt_name": "_warmbly.example.com",
            "txt_value": "warmbly-verify=abc",
        },
        body={"domain": "example.com", "admin_email": "admin@example.com"},
        check=_check_google_start,
    ),
    Case(
        "finish_google_grant",
        lambda c: c.emails.finish_google_grant(state="st", code="cd"),
        "POST",
        "/emails/grants/google/finish",
        GRANT,
        status=201,
        body={"state": "st", "code": "cd"},
        check=_check_grant,
    ),
    Case(
        "create_microsoft_consent_link",
        lambda c: c.emails.create_microsoft_consent_link(domain="example.com"),
        "POST",
        "/emails/grants/microsoft/consent-links",
        {
            "url": "https://login.microsoftonline.com/x",
            "expires_at": NOW,
            "consented": False,
        },
        body={"domain": "example.com"},
        check=_check_consent,
    ),
    Case(
        "retrieve_grant",
        lambda c: c.emails.retrieve_grant(GRANT_ID),
        "GET",
        f"/emails/grants/{GRANT_ID}",
        GRANT,
        check=_check_grant,
    ),
    Case(
        "check_grant",
        lambda c: c.emails.check_grant(GRANT_ID),
        "POST",
        f"/emails/grants/{GRANT_ID}/check",
        GRANT,
        check=_check_grant,
    ),
    Case(
        "delete_grant",
        lambda c: c.emails.delete_grant(GRANT_ID),
        "DELETE",
        f"/emails/grants/{GRANT_ID}",
        None,
        status=204,
        check=_check_none,
    ),
    Case(
        "connect_grant_users",
        lambda c: c.emails.connect_grant_users(
            GRANT_ID,
            user_ids=["a@example.com"],
            connect_all=False,
            import_options=IMPORT_OPTIONS,
        ),
        "POST",
        f"/emails/grants/{GRANT_ID}/connect",
        IMPORT,
        status=201,
        body={
            "user_ids": ["a@example.com"],
            "all": False,
            "options": IMPORT_OPTIONS,
        },
        check=_check_import,
    ),
    Case(
        "bulk_domain_setup",
        lambda c: c.emails.bulk_domain_setup(
            domains=["example.com"],
            tracking_label="track",
            redirect_url="https://example.org",
            tracking_hosts={"example.com": "t.example.com"},
            redirect_urls={"example.com": "https://example.net"},
            served_by="cloud",
        ),
        "POST",
        "/emails/domains/bulk",
        BULK_DOMAINS,
        body={
            "domains": ["example.com"],
            "tracking_label": "track",
            "redirect_url": "https://example.org",
            "tracking_hosts": {"example.com": "t.example.com"},
            "redirect_urls": {"example.com": "https://example.net"},
            "served_by": "cloud",
        },
        check=_check_bulk_domains,
    ),
    Case(
        "tracking_suggestion",
        lambda c: c.emails.tracking_suggestion("example.com"),
        "GET",
        "/emails/domains/example.com/tracking-suggestion",
        TRACKING_SUGGESTION,
        check=_check_suggestion,
    ),
    Case(
        "set_domain_tracking",
        lambda c: c.emails.set_domain_tracking("example.com", host="track.example.com"),
        "PUT",
        "/emails/domains/example.com/tracking",
        TRACKING_RESULT,
        body={"host": "track.example.com"},
        check=_check_tracking,
    ),
    Case(
        "set_domain_vendor_tracking",
        lambda c: c.emails.set_domain_vendor_tracking(
            "example.com", host="track.example.com"
        ),
        "POST",
        "/emails/domains/example.com/vendor-tracking",
        TRACKING_RESULT,
        body={"host": "track.example.com"},
        check=_check_tracking,
    ),
    Case(
        "set_domain_redirect",
        lambda c: c.emails.set_domain_redirect(
            "example.com",
            target_url="https://example.org",
            include_www=False,
            served_by="instance",
        ),
        "PUT",
        "/emails/domains/example.com/redirect",
        REDIRECT,
        body={
            "target_url": "https://example.org",
            "include_www": False,
            "served_by": "instance",
        },
        check=_check_redirect,
    ),
    Case(
        "verify_domain_redirect",
        lambda c: c.emails.verify_domain_redirect("example.com"),
        "POST",
        "/emails/domains/example.com/redirect/verify",
        REDIRECT,
        check=_check_redirect,
    ),
    Case(
        "verify_redirect_website",
        lambda c: c.emails.verify_redirect_website(
            "example.com", target_url="https://example.org"
        ),
        "POST",
        "/emails/domains/example.com/redirect/website",
        REDIRECT["website"],
        body={"target_url": "https://example.org"},
        check=_check_website,
    ),
    Case(
        "delete_domain_redirect",
        lambda c: c.emails.delete_domain_redirect("example.com"),
        "DELETE",
        "/emails/domains/example.com/redirect",
        None,
        status=204,
        check=_check_none,
    ),
    Case(
        "set_domain_vendor_forwarding",
        lambda c: c.emails.set_domain_vendor_forwarding(
            "example.com", url="https://example.org"
        ),
        "PUT",
        "/emails/domains/example.com/vendor-forwarding",
        VENDOR_DOMAIN,
        body={"url": "https://example.org"},
        check=_check_vendor_domain,
    ),
    Case(
        "create_vendor",
        lambda c: c.emails.create_vendor(
            vendor="inboxkit", fields={"api_key": "ik_x"}, label="Main"
        ),
        "POST",
        "/emails/vendors",
        VENDOR,
        status=201,
        body={"vendor": "inboxkit", "label": "Main", "fields": {"api_key": "ik_x"}},
        check=_check_vendor,
    ),
    Case(
        "update_vendor",
        lambda c: c.emails.update_vendor(VENDOR_ID, label="Renamed"),
        "PATCH",
        f"/emails/vendors/{VENDOR_ID}",
        VENDOR,
        body={"label": "Renamed"},
        check=_check_vendor,
    ),
    Case(
        "delete_vendor",
        lambda c: c.emails.delete_vendor(VENDOR_ID),
        "DELETE",
        f"/emails/vendors/{VENDOR_ID}",
        None,
        status=204,
        check=_check_none,
    ),
    Case(
        "list_vendor_mailboxes",
        lambda c: c.emails.list_vendor_mailboxes(
            VENDOR_ID, offset=0, limit=50, status="active"
        ),
        "GET",
        f"/emails/vendors/{VENDOR_ID}/mailboxes",
        VENDOR_MAILBOXES,
        query={"offset": "0", "limit": "50", "status": "active"},
        check=_check_vendor_mailboxes,
    ),
    Case(
        "import_vendor_mailboxes",
        lambda c: c.emails.import_vendor_mailboxes(
            VENDOR_ID,
            mailbox_ids=["vm_1"],
            connect_all=False,
            all_non_admin=False,
            new_only=True,
            import_options=IMPORT_OPTIONS,
        ),
        "POST",
        f"/emails/vendors/{VENDOR_ID}/import",
        IMPORT,
        status=201,
        body={
            "mailbox_ids": ["vm_1"],
            "all": False,
            "all_non_admin": False,
            "new_only": True,
            "options": IMPORT_OPTIONS,
        },
        check=_check_import,
    ),
    Case(
        "reconnect_vendor_mailboxes",
        lambda c: c.emails.reconnect_vendor_mailboxes(
            VENDOR_ID, email_account_ids=[EMAIL_ID]
        ),
        "POST",
        f"/emails/vendors/{VENDOR_ID}/reconnect",
        RECONNECT,
        status=202,
        body={"email_account_ids": [EMAIL_ID]},
        check=_check_reconnect,
    ),
    Case(
        "vendor_reconnect_status",
        lambda c: c.emails.vendor_reconnect_status(VENDOR_ID),
        "GET",
        f"/emails/vendors/{VENDOR_ID}/reconnect",
        RECONNECT,
        check=_check_reconnect,
    ),
    Case(
        "set_vendor_auto_add",
        lambda c: c.emails.set_vendor_auto_add(VENDOR_ID, enabled=True),
        "PUT",
        f"/emails/vendors/{VENDOR_ID}/auto-add",
        VENDOR,
        body={"enabled": True},
        check=_check_vendor,
    ),
    Case(
        "prepare_graphkit_vendor_link",
        lambda c: c.emails.prepare_graphkit_vendor_link(workspace_id=WORKSPACE_ID),
        "POST",
        "/emails/vendors/graphkit/link/prepare",
        PREPARED,
        body={"workspace_id": WORKSPACE_ID},
        check=_check_prepared,
    ),
    Case(
        "complete_graphkit_vendor_link",
        lambda c: c.emails.complete_graphkit_vendor_link(
            session_id="sess_1", mailbox_link_account=WORKSPACE_ID
        ),
        "POST",
        "/emails/vendors/graphkit/link/complete",
        VENDOR,
        body={"session_id": "sess_1", "mailbox_link_account": WORKSPACE_ID},
        check=_check_vendor,
    ),
]

LIST_CASES: list[Case] = [
    Case(
        "list_imports",
        lambda c: c.emails.list_imports(limit=20, cursor="abc"),
        "GET",
        "/emails/imports",
        {"data": [IMPORT], "pagination": PAGE},
        query={"limit": "20", "cursor": "abc"},
        check=_check_import,
    ),
    Case(
        "list_import_rows",
        lambda c: c.emails.list_import_rows(
            IMPORT_ID, status=["failed", "needs_signin"], cause="auth_failed"
        ),
        "GET",
        f"/emails/imports/{IMPORT_ID}/rows",
        {"data": [ROW], "pagination": PAGE},
        query={"status": "failed,needs_signin", "cause": "auth_failed"},
        check=_check_row,
    ),
    Case(
        "list_grants",
        lambda c: c.emails.list_grants(),
        "GET",
        "/emails/grants",
        {"data": [GRANT]},
        check=_check_grant,
    ),
    Case(
        "list_grant_users",
        lambda c: c.emails.list_grant_users(GRANT_ID),
        "GET",
        f"/emails/grants/{GRANT_ID}/users",
        {"data": [DIRECTORY_USER]},
        check=lambda r: (
            (r.upgrade is True and r.email_account_id == EMAIL_ID)
            or pytest.fail("directory user not populated")
        ),
    ),
    Case(
        "list_sending_domains",
        lambda c: c.emails.list_sending_domains(),
        "GET",
        "/emails/domains",
        {"data": [SENDING_DOMAIN]},
        check=lambda r: (
            (
                r.tracking_domains[0].verified is True
                and r.vendor_connection_ids == [VENDOR_ID]
                and r.redirect.served_by == "instance"
                and r.vendor_domain.vendor == "inboxkit"
                and r.auth_dmarc is True
            )
            or pytest.fail("sending domain not populated")
        ),
    ),
    Case(
        "vendor_catalog",
        lambda c: c.emails.vendor_catalog(),
        "GET",
        "/emails/vendors/catalog",
        {"data": [CATALOG_ENTRY]},
        check=lambda r: (
            (
                r.fields[0].secret is True
                and r.fields[0].help == "Settings, API."
                and r.key_help_url == "https://inboxkit.com/api"
                and r.signs_in is True
            )
            or pytest.fail("catalog entry not populated")
        ),
    ),
    Case(
        "list_vendors",
        lambda c: c.emails.list_vendors(),
        "GET",
        "/emails/vendors",
        {"data": [VENDOR]},
        check=_check_vendor,
    ),
]


def _assert_request(route: respx.Route, case: Case) -> None:
    req = route.calls.last.request
    assert req.method == case.method
    assert req.url.path == "/v1" + case.path
    assert dict(req.url.params) == case.query
    if case.body is None:
        assert req.content in (b"", b"null")
    else:
        assert json.loads(req.content) == case.body


def _mock(case: Case) -> respx.Route:
    route = respx.route(method=case.method, url=BASE_URL + case.path)
    if case.response is None:
        route.mock(return_value=httpx.Response(case.status))
    else:
        route.mock(return_value=httpx.Response(case.status, json=case.response))
    return route


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
@respx.mock
def test_sync(client: Warmbly, case: Case) -> None:
    route = _mock(case)
    result = case.call(client)
    _assert_request(route, case)
    case.check(result)


@pytest.mark.anyio
@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
@respx.mock
async def test_async(aclient: AsyncWarmbly, case: Case) -> None:
    route = _mock(case)
    result = await case.call(aclient)
    _assert_request(route, case)
    case.check(result)


@pytest.mark.parametrize("case", LIST_CASES, ids=[c.name for c in LIST_CASES])
@respx.mock
def test_sync_lists(client: Warmbly, case: Case) -> None:
    route = _mock(case)
    items = list(case.call(client))
    _assert_request(route, case)
    assert len(items) == 1
    case.check(items[0])


@pytest.mark.anyio
@pytest.mark.parametrize("case", LIST_CASES, ids=[c.name for c in LIST_CASES])
@respx.mock
async def test_async_lists(aclient: AsyncWarmbly, case: Case) -> None:
    route = _mock(case)
    items = [item async for item in case.call(aclient)]
    _assert_request(route, case)
    assert len(items) == 1
    case.check(items[0])


# -- multipart imports --------------------------------------------------------


def _parts(req: httpx.Request) -> bytes:
    assert req.headers["content-type"].startswith("multipart/form-data")
    return req.content


@respx.mock
def test_preview_import_file(client: Warmbly) -> None:
    route = respx.post(f"{BASE_URL}/emails/imports/preview").mock(
        return_value=httpx.Response(200, json=PREVIEW)
    )
    result = client.emails.preview_import(
        file=b"email,password\na@example.com,x\n",
        filename="boxes.csv",
        mapping={"0": "email"},
        import_options={"has_header": True},
    )
    req = route.calls.last.request
    body = _parts(req)
    assert "Idempotency-Key" not in req.headers
    assert b'name="file"; filename="boxes.csv"' in body
    assert b"a@example.com,x" in body
    assert b'name="mapping"' in body and b'{"0": "email"}' in body
    assert b'name="options"' in body and b'{"has_header": true}' in body
    assert b'name="text"' not in body
    _check_preview(result)


@respx.mock
def test_create_import_text(client: Warmbly) -> None:
    route = respx.post(f"{BASE_URL}/emails/imports").mock(
        return_value=httpx.Response(201, json=IMPORT)
    )
    result = client.emails.create_import(text="a@example.com:secret")
    body = _parts(route.calls.last.request)
    assert b'name="text"' in body and b"a@example.com:secret" in body
    assert b'name="file"' not in body and b'name="options"' not in body
    _check_import(result)


@pytest.mark.anyio
@respx.mock
async def test_preview_import_text_async(aclient: AsyncWarmbly) -> None:
    route = respx.post(f"{BASE_URL}/emails/imports/preview").mock(
        return_value=httpx.Response(200, json=PREVIEW)
    )
    result = await aclient.emails.preview_import(
        text="a@example.com", import_options={"on_existing": "skip"}
    )
    body = _parts(route.calls.last.request)
    assert b'name="text"' in body and b'{"on_existing": "skip"}' in body
    _check_preview(result)


@pytest.mark.anyio
@respx.mock
async def test_create_import_file_async(aclient: AsyncWarmbly) -> None:
    route = respx.post(f"{BASE_URL}/emails/imports").mock(
        return_value=httpx.Response(201, json=IMPORT)
    )
    result = await aclient.emails.create_import(
        file=b"x", filename="b.xlsx", content_type="application/vnd.ms-excel"
    )
    body = _parts(route.calls.last.request)
    assert b'filename="b.xlsx"' in body
    _check_import(result)
