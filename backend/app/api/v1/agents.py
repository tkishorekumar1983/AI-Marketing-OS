
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from app.registry.loader import load_agent_registry
from app.tenancy.context import get_tenant_context

router = APIRouter()

TenantContext = Annotated[dict[str, Any], Depends(get_tenant_context)]


@router.get("/agents", tags=["Agents"])
async def list_agents(
    tenant: TenantContext,
):
    """List registered agents for an authenticated active tenant."""
    registry = load_agent_registry()

    return {
        "product": registry["product"],
        "organization_id": tenant["organization_id"],
        "total": len(registry["agents"]),
        "agents": registry["agents"],
    }


@router.get("/agents/{agent_id}", tags=["Agents"])
async def get_agent(
    agent_id: str,
    tenant: TenantContext,
):
    """Return an agent only to a verified active tenant member."""
    registry = load_agent_registry()

    for agent in registry["agents"]:
        if agent["id"].upper() == agent_id.upper():
            return {
                "organization_id": tenant["organization_id"],
                "agent": agent,
            }

    raise HTTPException(
        status_code=404,
        detail=f"Agent {agent_id} not found.",
    )


@router.get("/departments", tags=["Departments"])
async def list_departments(
    tenant: TenantContext,
):
    """List agent departments for an authenticated active tenant."""
    registry = load_agent_registry()
    departments = {}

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
