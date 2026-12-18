
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError

from app.api.v1.approval_schemas import (
    ApprovalCreateRequest,
    ApprovalDecisionRequest,
)
from app.approvals.api_service import (
    decide_approval,
    get_approval,
    list_approvals,
    submit_approval,
)
from app.approvals.service import ApprovalError
from app.tenancy.context import get_tenant_context

router = APIRouter()
TenantContext = Annotated[dict[str, Any], Depends(get_tenant_context)]


def _handle_approval_error(exc: ApprovalError) -> HTTPException:
    message = str(exc)
    normalized = message.lower()

    if "not found" in normalized:
        return HTTPException(
            status_code=404,
            detail="Approval request not found.",
        )

    if (
        "no longer pending" in normalized
        or "not pending" in normalized
        or "expired" in normalized
    ):
        return HTTPException(status_code=409, detail=message)

    if (
        "permission" in normalized
        or "only an organization admin" in normalized
        or "requesters cannot approve" in normalized
        or "approver does not match" in normalized
    ):
        return HTTPException(status_code=403, detail=message)

    return HTTPException(status_code=422, detail=message)

def _serialize(record):
    return {
        "approval_id": record.request.approval_id,
        "organization_id": record.request.organization_id,
        "requesting_user_id": record.request.requesting_user_id,
        "agent_id": record.request.agent_id,
        "action_type": record.request.action_type,
        "payload": record.payload,
        "payload_hash": record.request.payload_hash,
        "status": record.request.status,
        "expires_at": record.request.expires_at.isoformat(),
        "decision": record.decision,
        "decided_by": record.decided_by,
        "decided_at": (
            record.decided_at.isoformat() if record.decided_at else None
        ),
    }


@router.post("/approvals", tags=["Approvals"], status_code=201)
async def create_approval(
    body: ApprovalCreateRequest,
    tenant: TenantContext,
):
    try:
        record = submit_approval(
            tenant_context=tenant,
            agent_id=body.agent_id,
            action_type=body.action_type,
            payload=body.payload,
            expires_at=body.expires_at,
        )
        return _serialize(record)
    except ApprovalError as exc:
        raise _handle_approval_error(exc) from exc


@router.get("/approvals", tags=["Approvals"])
async def get_approvals(tenant: TenantContext):
    try:
        records = list_approvals(tenant_context=tenant)
        return {
            "organization_id": tenant["organization_id"],
            "total": len(records),
            "approvals": [_serialize(record) for record in records],
        }
    except ApprovalError as exc:
        raise _handle_approval_error(exc) from exc


@router.get("/approvals/{approval_id}", tags=["Approvals"])
async def get_approval_by_id(
    approval_id: str,
    tenant: TenantContext,
):
    try:
        record = get_approval(
            tenant_context=tenant,
            approval_id=approval_id,
        )
        return _serialize(record)
    except ApprovalError as exc:
        raise _handle_approval_error(exc) from exc


@router.post(
    "/approvals/{approval_id}/decision",
    tags=["Approvals"],
)
async def submit_approval_decision(
    approval_id: str,
    body: ApprovalDecisionRequest,
    tenant: TenantContext,
):
    try:
        record = decide_approval(
            tenant_context=tenant,
            approval_id=approval_id,
            decision=body.decision,
            submitted_payload=body.payload,
        )
        return _serialize(record)
    except ApprovalError as exc:
        raise _handle_approval_error(exc) from exc
