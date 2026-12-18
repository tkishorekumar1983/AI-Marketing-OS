from datetime import datetime
from typing import Any

from app.approvals.repository import (
    ApprovalDecision,
    ApprovalRecord,
    ApprovalRepository,
    InMemoryApprovalRepository,
)
from app.approvals.repository import (
    ApprovalRecord,
    ApprovalRepository,
    InMemoryApprovalRepository,
)
from app.approvals.service import (
    ApprovalError,
    calculate_payload_hash,
    create_approval_request,
    require_approval_decision_permission,
    require_approval_submission_permission,
    validate_approval_decision,
)
from app.registry.loader import load_agent_registry


# Temporary process-local repository.
# Replace with a transactional database implementation only
# after an isolated development database is available.
approval_repository: ApprovalRepository = InMemoryApprovalRepository()


def _validate_agent(agent_id: str) -> None:
    registry = load_agent_registry()
    registered_ids = {
        agent["id"].upper()
        for agent in registry["agents"]
    }

    if agent_id.upper() not in registered_ids:
        raise ApprovalError("Agent is not registered.")


def submit_approval(
    *,
    tenant_context: dict[str, Any],
    agent_id: str,
    action_type: str,
    payload: dict[str, Any],
    expires_at: datetime,
) -> ApprovalRecord:
    require_approval_submission_permission(tenant_context)
    _validate_agent(agent_id)

    request = create_approval_request(
        organization_id=tenant_context["organization_id"],
        requesting_user_id=tenant_context["user_id"],
        agent_id=agent_id,
        action_type=action_type,
        payload=payload,
        expires_at=expires_at,
    )

    return approval_repository.create(
        ApprovalRecord(request=request, payload=payload)
    )


def list_approvals(
    *,
    tenant_context: dict[str, Any],
) -> list[ApprovalRecord]:
    require_approval_submission_permission(tenant_context)

    return approval_repository.list_for_organization(
        organization_id=tenant_context["organization_id"]
    )


def get_approval(
    *,
    tenant_context: dict[str, Any],
    approval_id: str,
) -> ApprovalRecord:
    require_approval_submission_permission(tenant_context)

    return approval_repository.get(
        organization_id=tenant_context["organization_id"],
        approval_id=approval_id,
    )


def decide_approval(
    *,
    tenant_context: dict[str, Any],
    approval_id: str,
    decision: ApprovalDecision,
    submitted_payload: dict[str, Any],
) -> ApprovalRecord:
    record = approval_repository.get(
        organization_id=tenant_context["organization_id"],
        approval_id=approval_id,
    )

    approver_user_id = tenant_context["user_id"]

    require_approval_decision_permission(
        tenant_context=tenant_context,
        approver_user_id=approver_user_id,
        requesting_user_id=record.request.requesting_user_id,
    )

    validate_approval_decision(
        request=record.request,
        tenant_context=tenant_context,
        approver_user_id=approver_user_id,
        submitted_payload=submitted_payload,
    )

    return approval_repository.decide(
        organization_id=tenant_context["organization_id"],
        approval_id=approval_id,
        approver_user_id=approver_user_id,
        decision=decision,
        submitted_payload_hash=calculate_payload_hash(submitted_payload),
    )