from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user
from app.tenancy.context import get_tenant_context
from app.registry.loader import load_agent_registry


client = TestClient(app)

ACTIVE_TENANT = {
    "user_id": "11111111-1111-1111-1111-111111111111",
    "organization_id": "22222222-2222-2222-2222-222222222222",
    "membership_id": "33333333-3333-3333-3333-333333333333",
    "role": "manager",
    "organization": {
        "id": "22222222-2222-2222-2222-222222222222",
        "name": "Test Organization",
        "status": "active",
    },
}


def override_tenant():
    return ACTIVE_TENANT


def override_user():
    return {
        "id": ACTIVE_TENANT["user_id"],
        "email": "test@example.com",
    }


def test_agents_require_authentication():
    app.dependency_overrides.clear()
    response = client.get(
        "/api/v1/agents",
        params={"organization_id": ACTIVE_TENANT["organization_id"]},
    )
    assert response.status_code == 401


def test_agents_reject_missing_tenant_context():
    app.dependency_overrides.clear()
    app.dependency_overrides[get_current_user] = override_user

    response = client.get("/api/v1/agents")
    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_active_tenant_can_read_agents():
    app.dependency_overrides.clear()
    app.dependency_overrides[get_tenant_context] = override_tenant

    response = client.get(
        "/api/v1/agents",
        params={"organization_id": ACTIVE_TENANT["organization_id"]},
    )

    assert response.status_code == 200
    assert response.json()["organization_id"] == ACTIVE_TENANT["organization_id"]
    assert response.json()["total"] == 44

    app.dependency_overrides.clear()


def test_agent_registry_remains_disabled():
    registry = load_agent_registry()

    assert len(registry["agents"]) == 44

    for agent in registry["agents"]:
        assert agent["status"] == "disabled"
        assert agent["execution_enabled"] is False
        assert agent["activation_allowed"] is False
        assert agent["external_publishing"] is False
        assert agent["tools_enabled"] == []


def test_departments_require_tenant_context():
    app.dependency_overrides.clear()
    app.dependency_overrides[get_tenant_context] = override_tenant

    response = client.get(
        "/api/v1/departments",
        params={"organization_id": ACTIVE_TENANT["organization_id"]},
    )

    assert response.status_code == 200
    assert response.json()["total_departments"] == 8

    app.dependency_overrides.clear()

def test_agent_list_does_not_expose_internal_configuration():
    app.dependency_overrides.clear()
    app.dependency_overrides[get_tenant_context] = override_tenant

    response = client.get(
        "/api/v1/agents",
        params={"organization_id": ACTIVE_TENANT["organization_id"]},
    )

    assert response.status_code == 200

    for agent in response.json()["agents"]:
        assert "configuration_path" not in agent
        assert "system_instructions_path" not in agent
        assert "tools_enabled" not in agent

    assert response.json()["total"] == 44
    app.dependency_overrides.clear()


def test_single_agent_does_not_expose_internal_configuration():
    app.dependency_overrides.clear()
    app.dependency_overrides[get_tenant_context] = override_tenant

    response = client.get(
        "/api/v1/agents/AG001",
        params={"organization_id": ACTIVE_TENANT["organization_id"]},
    )

    assert response.status_code == 200

    agent = response.json()["agent"]

    assert agent["id"] == "AG001"
    assert "configuration_path" not in agent
    assert "system_instructions_path" not in agent
    assert "tools_enabled" not in agent

    app.dependency_overrides.clear()
