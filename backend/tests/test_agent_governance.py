import pytest

from app.registry.governance import (
    AgentGovernanceError,
    require_agent_activation_permission,
    require_agent_execution_permission,
    require_external_action_permission,
)


def valid_agent() -> dict:
    return {
        "id": "AG_TEST",
        "status": "enabled",
        "execution_enabled": True,
        "implementation_status": "implemented",
        "autonomy": "supervised",
        "activation_allowed": True,
        "external_publishing": True,
    }


def test_execution_rejects_disabled_agent():
    agent = valid_agent()
    agent["status"] = "disabled"

    with pytest.raises(AgentGovernanceError, match="disabled"):
        require_agent_execution_permission(agent)


def test_execution_rejects_execution_disabled():
    agent = valid_agent()
    agent["execution_enabled"] = False

    with pytest.raises(AgentGovernanceError, match="execution is not enabled"):
        require_agent_execution_permission(agent)


def test_execution_rejects_unimplemented_agent():
    agent = valid_agent()
    agent["implementation_status"] = "specification_only"

    with pytest.raises(AgentGovernanceError, match="not implemented"):
        require_agent_execution_permission(agent)


def test_execution_rejects_recommendation_only_agent():
    agent = valid_agent()
    agent["autonomy"] = "recommendation_only"

    with pytest.raises(AgentGovernanceError, match="recommendations"):
        require_agent_execution_permission(agent)


def test_execution_allows_eligible_agent():
    require_agent_execution_permission(valid_agent())


def test_activation_rejects_unimplemented_agent():
    agent = valid_agent()
    agent["implementation_status"] = "specification_only"

    with pytest.raises(AgentGovernanceError, match="not implemented"):
        require_agent_activation_permission(agent)


def test_activation_rejects_unauthorized_agent():
    agent = valid_agent()
    agent["activation_allowed"] = False

    with pytest.raises(AgentGovernanceError, match="not authorized"):
        require_agent_activation_permission(agent)


def test_activation_allows_eligible_agent():
    require_agent_activation_permission(valid_agent())


def test_external_action_rejects_when_publishing_disabled():
    agent = valid_agent()
    agent["external_publishing"] = False

    with pytest.raises(AgentGovernanceError, match="external publishing"):
        require_external_action_permission(agent)


def test_external_action_also_checks_execution_permission():
    agent = valid_agent()
    agent["execution_enabled"] = False

    with pytest.raises(AgentGovernanceError, match="execution is not enabled"):
        require_external_action_permission(agent)


def test_external_action_allows_eligible_agent():
    require_external_action_permission(valid_agent())
