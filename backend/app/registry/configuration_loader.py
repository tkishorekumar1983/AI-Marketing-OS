
import json
from pathlib import Path
from typing import Any

from app.registry.loader import PROJECT_ROOT, load_agent_registry


class AgentConfigurationError(ValueError):
    """Raised when an agent configuration is missing or invalid."""


def _resolve_safe_path(relative_path: Any, agent_id: str, field: str) -> Path:
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise AgentConfigurationError(
            f"{agent_id}: Missing or invalid {field}."
        )

    candidate = (PROJECT_ROOT / relative_path).resolve()

    if not candidate.is_relative_to(PROJECT_ROOT.resolve()):
        raise AgentConfigurationError(
            f"{agent_id}: {field} points outside the project directory."
        )

    if not candidate.is_file():
        raise AgentConfigurationError(
            f"{agent_id}: File not found for {field}."
        )

    return candidate


def _find_agent(agent_id: str) -> dict[str, Any]:
    if not isinstance(agent_id, str) or not agent_id.strip():
        raise AgentConfigurationError("A valid agent ID is required.")

    registry = load_agent_registry()

    for agent in registry["agents"]:
        if agent["id"].casefold() == agent_id.strip().casefold():
            return agent

    raise AgentConfigurationError(f"Unknown agent: {agent_id}")


def load_agent_configuration(agent_id: str) -> dict[str, Any]:
    """Load and validate an agent's configuration and system instructions."""

    agent = _find_agent(agent_id)
    canonical_id = agent["id"]

    config_path = _resolve_safe_path(
        agent.get("configuration_path"),
        canonical_id,
        "configuration_path",
    )

    instructions_path = _resolve_safe_path(
        agent.get("system_instructions_path"),
        canonical_id,
        "system_instructions_path",
    )

    try:
        with config_path.open("r", encoding="utf-8-sig") as file:
            config = json.load(file)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise AgentConfigurationError(
            f"{canonical_id}: Configuration JSON is invalid."
        ) from exc

    if not isinstance(config, dict):
        raise AgentConfigurationError(
            f"{canonical_id}: Configuration must be a JSON object."
        )

    if config.get("agent_id") != canonical_id:
        raise AgentConfigurationError(
            f"{canonical_id}: Configuration agent_id does not match registry."
        )

    if config.get("name") != agent["name"]:
        raise AgentConfigurationError(
            f"{canonical_id}: Configuration name does not match registry."
        )

    governance = config.get("governance")

    if not isinstance(governance, dict):
        raise AgentConfigurationError(
            f"{canonical_id}: Governance configuration is required."
        )

    governance_fields = (
        "status",
        "implementation_status",
        "autonomy",
        "execution_enabled",
        "activation_allowed",
        "approval_required",
        "external_publishing",
        "tools_enabled",
    )

    for field in governance_fields:
        if field not in agent or field not in governance:
            raise AgentConfigurationError(
                f"{canonical_id}: Missing governance field '{field}'."
            )

        if governance[field] != agent[field]:
            raise AgentConfigurationError(
                f"{canonical_id}: Governance mismatch for '{field}'."
            )

    instructions = instructions_path.read_text(encoding="utf-8-sig").strip()

    if not instructions:
        raise AgentConfigurationError(
            f"{canonical_id}: System instructions are empty."
        )

    return {
        "agent": {
            "id": canonical_id,
            "name": agent["name"],
            "department": agent["department"],
            "version": agent.get("version"),
        },
        "configuration": config,
        "system_instructions": instructions,
        "governance": governance,
        "execution_allowed": False,
    }
