from datetime import datetime, timezone

import pytest

from app.audit.service import (
    AuditEventError,
    create_audit_event,
)


NOW = datetime(2026, 12, 18, 12, 30, tzinfo=timezone.utc)


def valid_event():
    return create_audit_event(
        actor_user_id="admin-001",
        organization_id="org-001",
        action="approval.approved",
        details={
            "approval_id": "approval-001",
            "agent_id": "AG001",
            "payload_hash": "a" * 64,
            "outcome": "approved",
        },
        now=NOW,
    )


def test_create_audit_event():
    event = valid_event()

    assert event.actor_user_id == "admin-001"
    assert event.organization_id == "org-001"
    assert event.action == "approval.approved"


def test_event_has_unique_id():
    assert valid_event().event_id != valid_event().event_id


def test_event_timestamp_is_timezone_aware():
    assert valid_event().occurred_at.tzinfo is not None


def test_audit_event_maps_to_existing_database_columns():
    record = valid_event().to_admin_audit_log()

    assert record["actor_user_id"] == "admin-001"
    assert record["organization_id"] == "org-001"
    assert record["action"] == "approval.approved"
    assert record["details"]["outcome"] == "approved"
    assert "event_id" in record["details"]


def test_reject_missing_actor():
    with pytest.raises(AuditEventError, match="actor_user_id"):
        create_audit_event(
            actor_user_id="",
            organization_id="org-001",
            action="approval.approved",
            details={},
        )


def test_reject_missing_organization():
    with pytest.raises(AuditEventError, match="organization_id"):
        create_audit_event(
            actor_user_id="admin-001",
            organization_id="",
            action="approval.approved",
            details={},
        )


def test_reject_invalid_action_format():
    with pytest.raises(AuditEventError, match="category.event"):
        create_audit_event(
            actor_user_id="admin-001",
            organization_id="org-001",
            action="INVALID ACTION",
            details={},
        )


def test_reject_non_object_details():
    with pytest.raises(AuditEventError, match="must be an object"):
        create_audit_event(
            actor_user_id="admin-001",
            organization_id="org-001",
            action="approval.approved",
            details=[],
        )


def test_reject_non_json_details():
    with pytest.raises(AuditEventError, match="valid JSON"):
        create_audit_event(
            actor_user_id="admin-001",
            organization_id="org-001",
            action="approval.approved",
            details={"invalid": float("nan")},
        )


def test_reject_naive_timestamp():
    with pytest.raises(AuditEventError, match="timezone"):
        create_audit_event(
            actor_user_id="admin-001",
            organization_id="org-001",
            action="approval.approved",
            details={},
            now=datetime(2026, 12, 18, 12, 30),
        )


def test_optional_target_user():
    event = create_audit_event(
        actor_user_id="admin-001",
        organization_id="org-001",
        action="membership.updated",
        target_user_id="user-002",
        details={"outcome": "success"},
        now=NOW,
    )

    assert event.target_user_id == "user-002"


def test_reject_empty_target_user():
    with pytest.raises(AuditEventError, match="target_user_id"):
        create_audit_event(
            actor_user_id="admin-001",
            organization_id="org-001",
            action="membership.updated",
            target_user_id="",
            details={},
        )
