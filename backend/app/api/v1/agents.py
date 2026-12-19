
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from app.registry.loader import load_agent_registry
from app.tenancy.context import get_tenant_context
from app.registry.configuration_loader import (
    AgentConfigurationError,
    load_agent_configuration,
)

router = APIRouter()

TenantContext = Annotated[dict[str, Any], Depends(get_tenant_context)]


class PublicAgent(BaseModel):
    """Allowlisted agent information for tenant-facing APIs."""

    model_config = ConfigDict(extra="ignore")

    id: str
    department: str
    name: str
    version: str
    status: str
    execution_enabled: bool
    approval_required: bool
    implementation_status: str
    autonomy: str
    external_publishing: bool
    activation_allowed: bool


def to_public_agent(agent: dict[str, Any]) -> dict[str, Any]:
    return PublicAgent.model_validate(agent).model_dump()


@router.get("/agents", tags=["Agents"])
async def list_agents(tenant: TenantContext):
    """List safe agent information for an authenticated active tenant."""
    registry = load_agent_registry()
    agents = [to_public_agent(agent) for agent in registry["agents"]]

    return {
        "product": registry["product"],
        "organization_id": tenant["organization_id"],
        "total": len(agents),
        "agents": agents,
    }


@router.get("/agents/{agent_id}", tags=["Agents"])
async def get_agent(agent_id: str, tenant: TenantContext):
    """Return safe information for one registered agent."""
    registry = load_agent_registry()

    for agent in registry["agents"]:
        if agent["id"].upper() == agent_id.upper():
            return {
                "organization_id": tenant["organization_id"],
                "agent": to_public_agent(agent),
            }

    raise HTTPException(
        status_code=404,
        detail="Agent not found.",
    )


@router.get("/departments", tags=["Departments"])
async def list_departments(tenant: TenantContext):
    """List agent departments for an authenticated active tenant."""
    registry = load_agent_registry()
    departments: dict[str, int] = {}

    for agent in registry["agents"]:
        department = agent["department"]
        departments[department] = departments.get(department, 0) + 1

    return {
        "organization_id": tenant["organization_id"],
        "total_departments": len(departments),
        "departments": [
            {"name": name, "agent_count": count}
            for name, count in departments.items()
        ],
    }

@router.get("/agents/{agent_id}/configuration", tags=["Agents"])
async def get_agent_configuration(
    agent_id: str,
    tenant: TenantContext,
):
    """Return safe, read-only configuration for an authenticated tenant."""

    try:
        result = load_agent_configuration(agent_id)
    except AgentConfigurationError as exc:
        message = str(exc)

        if message.startswith("Unknown agent:"):
            raise HTTPException(
                status_code=404,
                detail="Agent not found.",
            ) from exc

        raise HTTPException(
            status_code=422,
            detail="Agent configuration is invalid or unavailable.",
        ) from exc

    config = result["configuration"]

    safe_configuration = {
        "description": config.get("description"),
        "configuration": config.get("configuration", {}),
        "tenant_scope": config.get("tenant_scope", {}),
        "human_approval": config.get("human_approval", {}),
    }

    return {
        "organization_id": tenant["organization_id"],
        "agent": result["agent"],
        "configuration": safe_configuration,
        "governance": result["governance"],
        "execution_allowed": False,
    }
