from datetime import datetime, timedelta, timezone

import pytest

from app.approvals.service import (
    ApprovalError,
    calculate_payload_hash,
    create_approval_request,
    validate_approval_decision,
    require_approval_submission_permission,
    require_approval_decision_permission,
)


NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)

PAYLOAD = {
    "campaign_id": "CMP001",
    "action": "publish",
    "budget": 5000,
}


def create_request(**overrides):
    values = {
        "organization_id": "org-001",
        "requesting_user_id": "user-001",
        "agent_id": "AG001",
        "action_type": "campaign.publish",
        "payload": PAYLOAD,
        "expires_at": NOW + timedelta(hours=1),
        "now": NOW,
    }
    values.update(overrides)
    return create_approval_request(**values)


def valid_tenant_context():
    return {
        "organization_id": "org-001",
        "user_id": "admin-001",
        "role": "org_admin",
    }


def validate(request, **overrides):
    values = {
        "request": request,
        "tenant_context": valid_tenant_context(),
        "approver_user_id": "admin-001",
        "submitted_payload": PAYLOAD,
        "now": NOW,
    }
    values.update(overrides)
    return validate_approval_decision(**values)


def test_create_approval_request():
    request = create_request()

    assert request.organization_id == "org-001"
    assert request.requesting_user_id == "user-001"
    assert request.agent_id == "AG001"
    assert request.status == "pending"
    assert len(request.payload_hash) == 64


def test_payload_hash_is_deterministic():
    first = calculate_payload_hash({"a": 1, "b": 2})
    second = calculate_payload_hash({"b": 2, "a": 1})

    assert first == second


def test_payload_hash_changes_when_payload_changes():
    first = calculate_payload_hash(PAYLOAD)
    second = calculate_payload_hash({**PAYLOAD, "budget": 6000})

    assert first != second


def test_create_rejects_expired_request():
    with pytest.raises(ApprovalError, match="future"):
        create_request(expires_at=NOW)


def test_create_rejects_timezone_naive_expiry():
    with pytest.raises(ApprovalError, match="timezone"):
        create_request(expires_at=datetime(2026, 12, 18, 13, 0))


def test_eligible_org_admin_can_validate_approval():
    validate(create_request())


def test_non_admin_cannot_approve():
    context = valid_tenant_context()
    context["role"] = "manager"

    with pytest.raises(ApprovalError, match="organization admin"):
        validate(
            create_request(),
            tenant_context=context,
        )


def test_cross_organization_approval_is_rejected():
    context = valid_tenant_context()
    context["organization_id"] = "org-002"

    with pytest.raises(ApprovalError, match="organization context"):
        validate(
            create_request(),
            tenant_context=context,
        )


def test_requester_cannot_approve_own_request():
    with pytest.raises(ApprovalError, match="own requests"):
        validate(
            create_request(),
            approver_user_id="user-001",
            tenant_context={
                "organization_id": "org-001",
                "user_id": "user-001",
                "role": "org_admin",
            },
        )


def test_modified_payload_is_rejected():
    modified_payload = {**PAYLOAD, "budget": 9000}

    with pytest.raises(ApprovalError, match="payload"):
        validate(
            create_request(),
            submitted_payload=modified_payload,
        )


def test_expired_approval_is_rejected():
    request = create_request()

    with pytest.raises(ApprovalError, match="expired"):
        validate(
            request,
            now=NOW + timedelta(hours=2),
        )


def test_non_pending_approval_is_rejected():
    request = create_request()
    consumed_request = type(request)(
        **{**request.__dict__, "status": "consumed"}
    )

    with pytest.raises(ApprovalError, match="not pending"):
        validate(consumed_request)


def test_invalid_json_payload_is_rejected():
    with pytest.raises(ApprovalError, match="valid JSON"):
        calculate_payload_hash({"invalid": float("nan")})


def test_approver_must_match_authenticated_user():
    with pytest.raises(ApprovalError, match="authenticated user"):
        validate(
            create_request(),
            approver_user_id="different-user",
        )

import pytest

from app.approvals.service import (
    ApprovalError,
    require_approval_submission_permission,
    require_approval_decision_permission,
)


@pytest.mark.parametrize(
    "role",
    ["org_admin", "manager", "member", "viewer"],
)
def test_allowed_roles_can_submit_approval_requests(role):
    require_approval_submission_permission({"role": role})


def test_unknown_role_cannot_submit_approval_request():
    with pytest.raises(ApprovalError):
        require_approval_submission_permission({"role": "unknown"})


def test_only_org_admin_can_decide_approval():
    require_approval_decision_permission(
        tenant_context={
            "user_id": "admin-user",
            "role": "org_admin",
        },
        approver_user_id="admin-user",
        requesting_user_id="requester-user",
    )


@pytest.mark.parametrize("role", ["manager", "member", "viewer"])
def test_non_admin_cannot_decide_approval(role):
    with pytest.raises(ApprovalError):
        require_approval_decision_permission(
            tenant_context={
                "user_id": "other-user",
                "role": role,
            },
            approver_user_id="other-user",
            requesting_user_id="requester-user",
        )


def test_requester_cannot_decide_own_approval():
    with pytest.raises(ApprovalError):
        require_approval_decision_permission(
            tenant_context={
                "user_id": "requester-user",
                "role": "org_admin",
            },
            approver_user_id="requester-user",
            requesting_user_id="requester-user",
        )


def test_approver_must_match_authenticated_tenant_user():
    with pytest.raises(ApprovalError):
        require_approval_decision_permission(
            tenant_context={
                "user_id": "authenticated-user",
                "role": "org_admin",
            },
            approver_user_id="different-user",
            requesting_user_id="requester-user",
        )
