
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
REGISTRY_PATH = PROJECT_ROOT / "config" / "agent-registry.json"

REQUIRED_AGENT_COUNT = 44

REQUIRED_GOVERNANCE_DEFAULTS = {
    "status": "disabled",
    "implementation_status": "specification_only",
    "autonomy": "recommendation_only",
    "execution_enabled": False,
    "activation_allowed": False,
    "external_publishing": False,
    "tools_enabled": [],
}


def validate_agent(agent: dict[str, Any]) -> None:
    agent_id = agent.get("id", "UNKNOWN")

    for field, expected in REQUIRED_GOVERNANCE_DEFAULTS.items():
        if field not in agent:
            raise ValueError(
                f"{agent_id}: Missing governance field '{field}'."
            )

        actual = agent[field]

        if actual != expected:
            raise ValueError(
                f"{agent_id}: Invalid '{field}'. "
                f"Expected {expected!r}, got {actual!r}."
            )

    if not isinstance(agent.get("id"), str) or not agent["id"]:
        raise ValueError("Every agent must have a valid ID.")

    if not isinstance(agent.get("name"), str) or not agent["name"]:
        raise ValueError(f"{agent_id}: Agent name is required.")

    if not isinstance(agent.get("department"), str) or not agent["department"]:
        raise ValueError(f"{agent_id}: Department is required.")

    if not isinstance(agent["tools_enabled"], list):
        raise ValueError(f"{agent_id}: tools_enabled must be a list.")


@lru_cache(maxsize=1)
def load_agent_registry():
    if not REGISTRY_PATH.exists():
        raise FileNotFoundError(
            f"Agent registry not found: {REGISTRY_PATH}"
        )

    with REGISTRY_PATH.open("r", encoding="utf-8-sig") as file:
        registry = json.load(file)

    if not isinstance(registry, dict):
        raise ValueError("Invalid agent registry structure.")

    agents = registry.get("agents", [])

    if not isinstance(agents, list):
        raise ValueError("Registry agents must be a list.")

    if len(agents) != REQUIRED_AGENT_COUNT:
        raise ValueError(
            f"Expected {REQUIRED_AGENT_COUNT} agents, found {len(agents)}."
        )

    ids = [agent.get("id") for agent in agents if isinstance(agent, dict)]

    if len(ids) != len(agents):
        raise ValueError("Every agent must be a JSON object.")

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate agent IDs found.")

    for agent in agents:
        validate_agent(agent)

    return registry
