
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.registry.governance import (
    AgentGovernanceError,
    require_agent_execution_permission,
)
from app.registry.loader import load_agent_registry


class AgentRuntimeError(Exception):
    """Raised when an agent runtime request cannot be processed."""


def get_registered_agent(agent_id: str) -> dict[str, Any]:
    """Resolve an agent exclusively from the trusted registry."""
    if not isinstance(agent_id, str) or not agent_id.strip():
        raise AgentRuntimeError("A valid agent ID is required.")

    registry = load_agent_registry()

    for agent in registry["agents"]:
        if agent["id"].casefold() == agent_id.strip().casefold():
            return agent

    raise AgentRuntimeError("Agent not found.")


def validate_execution_request(
    agent_id: str,
    tenant_context: dict[str, Any],
    input_data: dict[str, Any],
) -> dict[str, Any]:
    """Validate tenant identity, input and governance before execution."""
    if not tenant_context.get("organization_id"):
        raise AgentRuntimeError("Organization context is required.")

    if not tenant_context.get("user_id"):
        raise AgentRuntimeError("Authenticated user context is required.")

    if not isinstance(input_data, dict):
        raise AgentRuntimeError("Input must be a JSON object.")

    agent = get_registered_agent(agent_id)

    try:
        require_agent_execution_permission(agent)
    except AgentGovernanceError as exc:
        raise AgentRuntimeError(str(exc)) from exc

    return agent


def submit_execution_request(
    agent_id: str,
    tenant_context: dict[str, Any],
    input_data: dict[str, Any],
) -> dict[str, Any]:
    """
    Validate an execution request.

    This foundation deliberately does not execute agent code or external
    actions. A real provider and an implemented agent are prerequisites.
    """
    agent = validate_execution_request(
        agent_id=agent_id,
        tenant_context=tenant_context,
        input_data=input_data,
    )

    return {
        "request_id": str(uuid4()),
        "organization_id": tenant_context["organization_id"],
        "requested_by": tenant_context["user_id"],
        "agent_id": agent["id"],
        "agent_name": agent["name"],
        "status": "execution_not_configured",
        "accepted": False,
        "message": (
            "The agent passed governance validation, but an execution "
            "provider and implementation are not configured."
        ),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
