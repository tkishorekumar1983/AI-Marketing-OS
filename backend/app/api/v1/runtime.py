
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.runtime.service import (
    AgentRuntimeError,
    submit_execution_request,
)
from app.tenancy.context import get_tenant_context

router = APIRouter()

TenantContext = Annotated[dict[str, Any], Depends(get_tenant_context)]


class AgentExecutionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    input: dict[str, Any] = Field(default_factory=dict)


@router.post("/agents/{agent_id}/execute", tags=["Agent Runtime"])
async def execute_agent(
    agent_id: str,
    request: AgentExecutionRequest,
    tenant: TenantContext,
):
    """Validate an agent execution request within the active tenant."""
    try:
        return submit_execution_request(
            agent_id=agent_id,
            tenant_context=tenant,
            input_data=request.input,
        )
    except AgentRuntimeError as exc:
        message = str(exc)

        if message == "Agent not found.":
            raise HTTPException(status_code=404, detail=message) from exc

        if (
            "disabled" in message.lower()
            or "not enabled" in message.lower()
            or "not implemented" in message.lower()
            or "recommendations" in message.lower()
            or "not authorized" in message.lower()
        ):
            raise HTTPException(status_code=403, detail=message) from exc

        raise HTTPException(status_code=422, detail=message) from exc
