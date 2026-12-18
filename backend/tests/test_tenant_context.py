from types import SimpleNamespace
from uuid import UUID

import httpx
import pytest
from fastapi import HTTPException

from app.tenancy import context


ORG_ID = UUID("22222222-2222-2222-2222-222222222222")
USER_ID = "11111111-1111-1111-1111-111111111111"

USER = {
    "id": USER_ID,
    "_access_token": "mock-user-token",
}

ACTIVE_MEMBERSHIP = [{
    "id": "33333333-3333-3333-3333-333333333333",
    "organization_id": str(ORG_ID),
    "user_id": USER_ID,
    "role": "manager",
    "status": "active",
    "organizations": {
        "id": str(ORG_ID),
        "name": "Test Organization",
        "slug": "test-organization",
        "status": "active",
    },
}]


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.payload = payload

    def json(self):
        return self.payload


class FakeAsyncClient:
    response = None
    error = None
    last_request = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url, params=None, headers=None):
        FakeAsyncClient.last_request = {
            "url": url,
            "params": params,
            "headers": headers,
        }
        if FakeAsyncClient.error:
            raise FakeAsyncClient.error
        return FakeAsyncClient.response


@pytest.fixture(autouse=True)
def mock_supabase(monkeypatch):
    FakeAsyncClient.response = None
    FakeAsyncClient.error = None
    FakeAsyncClient.last_request = None

    monkeypatch.setattr(context.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(
        context,
        "get_settings",
        lambda: SimpleNamespace(
            supabase_url="https://example.supabase.co",
            supabase_publishable_key="mock-publishable-key",
        ),
    )


@pytest.mark.asyncio
async def test_active_membership_in_active_organization_is_allowed():
    FakeAsyncClient.response = FakeResponse(200, ACTIVE_MEMBERSHIP)

    result = await context.get_tenant_context(ORG_ID, USER)

    assert result["user_id"] == USER_ID
    assert result["organization_id"] == str(ORG_ID)
    assert result["role"] == "manager"
    assert result["organization"]["status"] == "active"


@pytest.mark.asyncio
async def test_user_without_membership_is_rejected():
    FakeAsyncClient.response = FakeResponse(200, [])

    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(ORG_ID, USER)

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_ambiguous_multiple_memberships_fail_closed():
    FakeAsyncClient.response = FakeResponse(
        200,
        ACTIVE_MEMBERSHIP + ACTIVE_MEMBERSHIP,
    )

    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(ORG_ID, USER)

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_missing_organization_relationship_is_rejected():
    membership = [dict(ACTIVE_MEMBERSHIP[0])]
    membership[0]["organizations"] = None
    FakeAsyncClient.response = FakeResponse(200, membership)

    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(ORG_ID, USER)

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_inactive_membership_is_rejected():
    membership = [dict(ACTIVE_MEMBERSHIP[0])]
    membership[0]["status"] = "suspended"
    FakeAsyncClient.response = FakeResponse(200, membership)

    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(ORG_ID, USER)

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_suspended_organization_is_rejected():
    membership = [dict(ACTIVE_MEMBERSHIP[0])]
    membership[0]["organizations"] = dict(
        ACTIVE_MEMBERSHIP[0]["organizations"]
    )
    membership[0]["organizations"]["status"] = "suspended"
    FakeAsyncClient.response = FakeResponse(200, membership)

    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(ORG_ID, USER)

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_invalid_supabase_token_is_rejected():
    FakeAsyncClient.response = FakeResponse(401, {})

    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(ORG_ID, USER)

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_supabase_failure_does_not_grant_access():
    FakeAsyncClient.response = FakeResponse(500, {})

    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(ORG_ID, USER)

    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_incomplete_user_context_is_rejected():
    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(
            ORG_ID,
            {"id": USER_ID},
        )

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_supabase_query_uses_user_token_and_active_filters():
    FakeAsyncClient.response = FakeResponse(200, ACTIVE_MEMBERSHIP)

    await context.get_tenant_context(ORG_ID, USER)

    request = FakeAsyncClient.last_request

    assert request["headers"]["Authorization"] == "Bearer mock-user-token"
    assert request["headers"]["apikey"] == "mock-publishable-key"
    assert request["params"]["organization_id"] == f"eq.{ORG_ID}"
    assert request["params"]["user_id"] == f"eq.{USER_ID}"
    assert request["params"]["status"] == "eq.active"
    assert request["params"]["organizations.status"] == "eq.active"

@pytest.mark.asyncio
async def test_membership_for_different_organization_is_rejected():
    membership = [dict(ACTIVE_MEMBERSHIP[0])]
    membership[0]["organization_id"] = (
        "44444444-4444-4444-4444-444444444444"
    )
    FakeAsyncClient.response = FakeResponse(200, membership)

    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(ORG_ID, USER)

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_membership_for_different_user_is_rejected():
    membership = [dict(ACTIVE_MEMBERSHIP[0])]
    membership[0]["user_id"] = (
        "55555555-5555-5555-5555-555555555555"
    )
    FakeAsyncClient.response = FakeResponse(200, membership)

    with pytest.raises(HTTPException) as exc:
        await context.get_tenant_context(ORG_ID, USER)

    assert exc.value.status_code == 403
