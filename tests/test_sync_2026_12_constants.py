"""Error codes and OAuth discovery fields added on the server since the last sync."""

from __future__ import annotations

import httpx
import pytest
import respx

from warmbly import ErrorCode
from warmbly.oauth import async_discover, clear_discovery_cache, discover
from warmbly.oauth._discovery import WELL_KNOWN_PATH

ISSUER = "https://api.warmbly.com"

# Server metadata document, as OAuthServerMetadata writes it.
DOCUMENT = {
    "issuer": ISSUER,
    "authorization_response_iss_parameter_supported": True,
    "graphkit_workspace_supported": True,
    "client_id_metadata_document_supported": True,
    "authorization_endpoint": "https://app.warmbly.com/oauth/authorize",
    "token_endpoint": f"{ISSUER}/v1/oauth/token",
    "revocation_endpoint": f"{ISSUER}/v1/oauth/revoke",
    "registration_endpoint": f"{ISSUER}/v1/oauth/register",
    "response_types_supported": ["code"],
    "grant_types_supported": ["authorization_code", "refresh_token"],
    "code_challenge_methods_supported": ["S256"],
    "token_endpoint_auth_methods_supported": [
        "none",
        "client_secret_basic",
        "client_secret_post",
    ],
    "scopes_supported": ["read_team", "manage_team", "graphkit"],
}


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    clear_discovery_cache()


@respx.mock
def test_discovery_reads_registration_and_metadata_document_flags() -> None:
    respx.get(f"{ISSUER}{WELL_KNOWN_PATH}").mock(
        return_value=httpx.Response(200, json=DOCUMENT)
    )
    meta = discover(ISSUER, use_cache=False)
    assert meta.registration_endpoint == f"{ISSUER}/v1/oauth/register"
    assert meta.client_id_metadata_document_supported is True
    assert meta.authorization_response_iss_parameter_supported is True
    assert meta.scopes_supported == ["read_team", "manage_team", "graphkit"]
    # Unmodelled flags stay readable as extras and never fail parsing.
    assert (meta.model_extra or {}) == {"graphkit_workspace_supported": True}


@respx.mock
@pytest.mark.anyio
async def test_async_discovery_reads_registration_endpoint() -> None:
    respx.get(f"{ISSUER}{WELL_KNOWN_PATH}").mock(
        return_value=httpx.Response(200, json=DOCUMENT)
    )
    meta = await async_discover(ISSUER, use_cache=False)
    assert meta.registration_endpoint == f"{ISSUER}/v1/oauth/register"
    assert meta.client_id_metadata_document_supported is True


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("AGENCY_CLIENT_ON_TRIAL", "agency_client_on_trial"),
        ("AGENCY_PLAN_REQUIRED", "agency_plan_required"),
        ("INVALID_BODY", "invalid_body"),
        ("CLOUDFLARE_CONNECT_REQUIRED", "cloudflare_connect_required"),
        ("CLOUDFLARE_IN_USE", "cloudflare_in_use"),
        ("CLOUDFLARE_SIGN_IN_UNAVAILABLE", "cloudflare_sign_in_unavailable"),
        ("CLOUDFLARE_TOKEN_INVALID", "cloudflare_token_invalid"),
        ("CLOUDFLARE_ZONE_MISSING", "cloudflare_zone_missing"),
        ("COMPANYENRICH_CONTACT_CHANGED", "companyenrich_contact_changed"),
        ("COMPANYENRICH_CREDITS_REQUIRED", "companyenrich_credits_required"),
        ("COMPANYENRICH_FORBIDDEN", "companyenrich_forbidden"),
        ("COMPANYENRICH_INVALID_INPUT", "companyenrich_invalid_input"),
        ("COMPANYENRICH_INVALID_RESPONSE", "companyenrich_invalid_response"),
        ("COMPANYENRICH_KEY_REJECTED", "companyenrich_key_rejected"),
        ("COMPANYENRICH_NOT_CONNECTED", "companyenrich_not_connected"),
        ("COMPANYENRICH_NOT_FOUND", "companyenrich_not_found"),
        ("COMPANYENRICH_RATE_LIMITED", "companyenrich_rate_limited"),
        ("COMPANYENRICH_REQUEST_REJECTED", "companyenrich_request_rejected"),
        ("COMPANYENRICH_SAVE_FAILED", "companyenrich_save_failed"),
        ("COMPANYENRICH_UNAVAILABLE", "companyenrich_unavailable"),
        ("CONNECT_METHOD_UNAVAILABLE", "connect_method_unavailable"),
        ("CONNECTION_UNCHANGEABLE", "connection_unchangeable"),
        ("DRAFT_SEND_UNCERTAIN", "draft_send_uncertain"),
        ("INVALID_STEP_ORDER", "invalid_step_order"),
        ("MAILBOX_IMPORT_IN_PROGRESS", "mailbox_import_in_progress"),
        ("MAILBOX_VENDOR_GRAPHKIT_NOT_LINKED", "mailbox_vendor_graphkit_not_linked"),
        (
            "MAILBOX_VENDOR_GRAPHKIT_UNAVAILABLE",
            "mailbox_vendor_graphkit_unavailable",
        ),
        (
            "MAILBOX_VENDOR_IMPORT_CREDENTIAL_REQUIRES_SESSION",
            "mailbox_vendor_import_credential_requires_session",
        ),
        ("PLACEMENT_MANAGED_COPY", "placement_managed_copy"),
        ("PLACEMENT_MANAGED_UNAVAILABLE", "placement_managed_unavailable"),
        ("STEP_ORDER_BRANCHED", "step_order_branched"),
        ("STEP_ORDER_CAMPAIGN_ACTIVE", "step_order_campaign_active"),
        ("STEP_ORDER_NO_SUBJECT", "step_order_no_subject"),
        ("STEP_ORDER_STARTED", "step_order_started"),
        ("DIAG_SEND_NOT_DUE", "SEND_NOT_DUE"),
        ("DIAG_SEND_NOT_STARTED", "SEND_NOT_STARTED"),
    ],
)
def test_new_error_codes(name: str, value: str) -> None:
    assert getattr(ErrorCode, name) == value
