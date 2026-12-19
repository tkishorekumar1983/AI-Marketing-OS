
import pytest

from app.runtime.service import (
    AgentRuntimeError,
    get_registered_agent,
    submit_execution_request,
)


def tenant_context():
    return {
        "organization_id": "org-test-001",
        "user_id": "user-test-001",
        "role": "org_admin",
    }


def test_registered_agent_is_loaded_from_registry():
    agent = get_registered_agent("AG001")

    assert agent["id"] == "AG001"
    assert agent["status"] == "disabled"


def test_unknown_agent_is_rejected():
    with pytest.raises(AgentRuntimeError, match="Agent not found"):
        get_registered_agent("UNKNOWN")


def test_disabled_agent_execution_is_rejected():
    with pytest.raises(AgentRuntimeError, match="disabled"):
        submit_execution_request(
            agent_id="AG001",
            tenant_context=tenant_context(),
            input_data={"task": "Create a campaign plan"},
        )


def test_missing_organization_is_rejected():
    with pytest.raises(AgentRuntimeError, match="Organization context"):
        submit_execution_request(
            agent_id="AG001",
            tenant_context={
                "user_id": "user-test-001",
            },
            input_data={},
        )


def test_missing_user_is_rejected():
    with pytest.raises(AgentRuntimeError, match="Authenticated user"):
        submit_execution_request(
            agent_id="AG001",
            tenant_context={
                "organization_id": "org-test-001",
            },
            input_data={},
        )


def test_invalid_input_is_rejected():
    with pytest.raises(AgentRuntimeError, match="JSON object"):
        submit_execution_request(
            agent_id="AG001",
            tenant_context=tenant_context(),
            input_data="invalid",
        )
