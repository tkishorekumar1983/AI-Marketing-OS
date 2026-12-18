from typing import Any


class AgentGovernanceError(Exception):
    """Raised when an agent violates its governance policy."""


def require_agent_execution_permission(
    agent: dict[str, Any],
) -> None:
    agent_id = agent.get("id", "UNKNOWN")

    if agent.get("status") != "enabled":
        raise AgentGovernanceError(f"{agent_id} is disabled.")

    if agent.get("execution_enabled") is not True:
        raise AgentGovernanceError(
            f"{agent_id} execution is not enabled."
        )

    if agent.get("implementation_status") != "implemented":
        raise AgentGovernanceError(
            f"{agent_id} is not implemented."
        )

    if agent.get("autonomy") == "recommendation_only":
        raise AgentGovernanceError(
            f"{agent_id} is restricted to recommendations."
        )


def require_agent_activation_permission(
    agent: dict[str, Any],
) -> None:
    agent_id = agent.get("id", "UNKNOWN")

    if agent.get("implementation_status") != "implemented":
        raise AgentGovernanceError(
            f"{agent_id} is not implemented."
        )

    if agent.get("activation_allowed") is not True:
        raise AgentGovernanceError(
            f"{agent_id} activation is not authorized."
        )


def require_external_action_permission(
    agent: dict[str, Any],
) -> None:
    agent_id = agent.get("id", "UNKNOWN")

    require_agent_execution_permission(agent)

    if agent.get("external_publishing") is not True:
        raise AgentGovernanceError(
            f"{agent_id} external publishing is not authorized."
        )
