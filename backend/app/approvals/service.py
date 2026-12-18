import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


class ApprovalError(Exception):
    """Raised when an approval request violates approval policy."""


@dataclass(frozen=True)
class ApprovalRequest:
    approval_id: str
    organization_id: str
    requesting_user_id: str
    agent_id: str
    action_type: str
    payload_hash: str
    expires_at: datetime
    status: str = "pending"


def calculate_payload_hash(payload: dict[str, Any]) -> str:
    try:
        canonical_payload = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ApprovalError("Approval payload must be valid JSON data.") from exc

    return hashlib.sha256(canonical_payload.encode("utf-8")).hexdigest()


def create_approval_request(
    *,
    organization_id: str,
    requesting_user_id: str,
    agent_id: str,
    action_type: str,
    payload: dict[str, Any],
    expires_at: datetime,
    now: datetime | None = None,
) -> ApprovalRequest:
    current_time = now or datetime.now(timezone.utc)

    if expires_at.tzinfo is None or current_time.tzinfo is None:
        raise ApprovalError("Approval timestamps must include a timezone.")

    if expires_at <= current_time:
        raise ApprovalError("Approval expiry must be in the future.")

    required_values = {
        "organization_id": organization_id,
        "requesting_user_id": requesting_user_id,
        "agent_id": agent_id,
        "action_type": action_type,
    }

    if any(not isinstance(value, str) or not value.strip()
           for value in required_values.values()):
        raise ApprovalError("Approval identity and action fields are required.")

    return ApprovalRequest(
        approval_id=str(uuid4()),
        organization_id=organization_id,
        requesting_user_id=requesting_user_id,
        agent_id=agent_id,
        action_type=action_type,
        payload_hash=calculate_payload_hash(payload),
        expires_at=expires_at,
    )


def validate_approval_decision(
    *,
    request: ApprovalRequest,
    tenant_context: dict[str, Any],
    approver_user_id: str,
    submitted_payload: dict[str, Any],
    now: datetime | None = None,
) -> None:
    current_time = now or datetime.now(timezone.utc)

    if current_time.tzinfo is None:
        raise ApprovalError("Current timestamp must include a timezone.")

    if request.status != "pending":
        raise ApprovalError("Approval request is not pending.")

    if request.expires_at.tzinfo is None:
        raise ApprovalError("Approval expiry must include a timezone.")

    if request.expires_at <= current_time:
        raise ApprovalError("Approval request has expired.")

    if tenant_context.get("organization_id") != request.organization_id:
        raise ApprovalError("Approval organization context mismatch.")

    if tenant_context.get("user_id") != approver_user_id:
        raise ApprovalError("Approver does not match authenticated user.")

    if tenant_context.get("role") != "org_admin":
        raise ApprovalError("Only an organization admin can approve this request.")

    if approver_user_id == request.requesting_user_id:
        raise ApprovalError("Requesters cannot approve their own requests.")

    submitted_hash = calculate_payload_hash(submitted_payload)

    if submitted_hash != request.payload_hash:
        raise ApprovalError("Approval payload does not match the requested action.")
def require_approval_submission_permission(
    tenant_context: dict[str, Any],
) -> None:
    allowed_roles = {"org_admin", "manager", "member", "viewer"}

    if tenant_context.get("role") not in allowed_roles:
        raise ApprovalError(
            "This organization role cannot submit approval requests."
        )


def require_approval_decision_permission(
    *,
    tenant_context: dict[str, Any],
    approver_user_id: str,
    requesting_user_id: str,
) -> None:
    if tenant_context.get("user_id") != approver_user_id:
        raise ApprovalError(
            "Approver does not match authenticated user."
        )

    if tenant_context.get("role") != "org_admin":
        raise ApprovalError(
            "Only an organization admin can approve or reject requests."
        )

    if approver_user_id == requesting_user_id:
        raise ApprovalError(
            "Requesters cannot approve their own requests."
        )