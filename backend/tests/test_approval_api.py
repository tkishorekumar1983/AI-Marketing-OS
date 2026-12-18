from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.tenancy.context import get_tenant_context
from app.approvals.api_service import (
    approval_repository,
)
from app.approvals.repository import InMemoryApprovalRepository


client = TestClient(app)

ORG_A = "22222222-2222-2222-2222-222222222222"
ORG_B = "99999999-9999-9999-9999-999999999999"
USER_A = "11111111-1111-1111-1111-111111111111"
USER_ADMIN = "44444444-4444-4444-4444-444444444444"

tenant = {
    "user_id": USER_A,
    "organization_id": ORG_A,
    "membership_id": "33333333-3333-3333-3333-333333333333",
    "role": "manager",
    "organization": {"id": ORG_A, "name": "Test Org", "status": "active"},
}


@pytest.fixture(autouse=True)
def isolated_approval_environment(monkeypatch):
    import app.api.v1.approvals as approval_routes
    import app.approvals.api_service as approval_service

    repository = InMemoryApprovalRepository()
    monkeypatch.setattr(approval_service, "approval_repository", repository)
    monkeypatch.setattr(approval_routes, "approval_repository", repository, raising=False)

    current_tenant = dict(tenant)
    app.dependency_overrides[get_tenant_context] = lambda: current_tenant

    yield current_tenant

    app.dependency_overrides.clear()


def create_request():
    return client.post(
        "/api/v1/approvals",
        json={
            "agent_id": "AG001",
            "action_type": "campaign_publish",
            "payload": {"campaign_id": "CMP-001", "approved_budget": 1000},
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        },
    )


def test_manager_can_submit_approval():
    response = create_request()

    assert response.status_code == 201
    assert response.json()["status"] == "pending"
    assert response.json()["organization_id"] == ORG_A


def test_unregistered_agent_cannot_submit():
    response = client.post(
        "/api/v1/approvals",
        json={
            "agent_id": "AG999",
            "action_type": "campaign_publish",
            "payload": {"campaign_id": "CMP-001"},
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        },
    )

    assert response.status_code == 422


def test_approval_list_is_organization_scoped():
    create_request()

    response = client.get("/api/v1/approvals")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["organization_id"] == ORG_A


def test_other_organization_cannot_read_approval(isolated_approval_environment):
    created = create_request().json()
    isolated_approval_environment["organization_id"] = ORG_B

    response = client.get(f"/api/v1/approvals/{created['approval_id']}")

    assert response.status_code == 404


def test_non_admin_cannot_decide_approval(isolated_approval_environment):
    created = create_request().json()
    isolated_approval_environment["user_id"] = USER_ADMIN
    isolated_approval_environment["role"] = "manager"

    response = client.post(
        f"/api/v1/approvals/{created['approval_id']}/decision",
        json={
            "decision": "approved",
            "payload": created["payload"],
        },
    )

    assert response.status_code == 403


def test_org_admin_can_decide_another_users_request(isolated_approval_environment):
    created = create_request().json()
    isolated_approval_environment["user_id"] = USER_ADMIN
    isolated_approval_environment["role"] = "org_admin"

    response = client.post(
        f"/api/v1/approvals/{created['approval_id']}/decision",
        json={
            "decision": "approved",
            "payload": created["payload"],
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "approved"
    assert response.json()["decided_by"] == USER_ADMIN


def test_requester_cannot_approve_own_request(isolated_approval_environment):
    created = create_request().json()
    isolated_approval_environment["role"] = "org_admin"

    response = client.post(
        f"/api/v1/approvals/{created['approval_id']}/decision",
        json={
            "decision": "approved",
            "payload": created["payload"],
        },
    )

    assert response.status_code == 403


def test_payload_tampering_is_rejected(isolated_approval_environment):
    created = create_request().json()
    isolated_approval_environment["user_id"] = USER_ADMIN
    isolated_approval_environment["role"] = "org_admin"

    response = client.post(
        f"/api/v1/approvals/{created['approval_id']}/decision",
        json={
            "decision": "approved",
            "payload": {"campaign_id": "CMP-001", "approved_budget": 9000},
        },
    )

    assert response.status_code == 422


def test_duplicate_decision_is_rejected(isolated_approval_environment):
    created = create_request().json()
    isolated_approval_environment["user_id"] = USER_ADMIN
    isolated_approval_environment["role"] = "org_admin"

    decision_body = {
        "decision": "approved",
        "payload": created["payload"],
    }

    first = client.post(
        f"/api/v1/approvals/{created['approval_id']}/decision",
        json=decision_body,
    )
    second = client.post(
        f"/api/v1/approvals/{created['approval_id']}/decision",
        json=decision_body,
    )

    assert first.status_code == 200
    assert second.status_code == 409