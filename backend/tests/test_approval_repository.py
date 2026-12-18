from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from app.approvals.repository import (
    ApprovalRecord,
    InMemoryApprovalRepository,
)
from app.approvals.service import (
    ApprovalError,
    calculate_payload_hash,
    create_approval_request,
)


NOW = datetime.now(timezone.utc)
PAYLOAD = {
    "campaign_id": "CMP001",
    "action": "publish",
    "budget": 5000,
}


def make_record(payload=None):
    actual_payload = dict(payload or PAYLOAD)
    request = create_approval_request(
        organization_id="org-001",
        requesting_user_id="requester-001",
        agent_id="AG001",
        action_type="publish_campaign",
        payload=actual_payload,
        expires_at=NOW + timedelta(hours=1),
        now=NOW,
    )
    return ApprovalRecord(request=request, payload=actual_payload)


def make_repository():
    repository = InMemoryApprovalRepository()
    record = make_record()
    repository.create(record)
    return repository, record


def decide(repository, record, decision="approved", now=NOW):
    return repository.decide(
        organization_id=record.request.organization_id,
        approval_id=record.request.approval_id,
        approver_user_id="admin-001",
        decision=decision,
        submitted_payload_hash=record.request.payload_hash,
        now=now,
    )


def test_create_rejects_payload_hash_mismatch():
    record = make_record()
    tampered_request = replace(record.request, payload_hash="0" * 64)
    tampered_record = ApprovalRecord(
    request=tampered_request,
    payload=record.payload,
    decision=record.decision,
    decided_by=record.decided_by,
    decided_at=record.decided_at,
)

    repository = InMemoryApprovalRepository()

    with pytest.raises(ApprovalError, match="hash"):
        repository.create(tampered_record)


def test_create_stores_defensive_copy_of_payload():
    repository = InMemoryApprovalRepository()
    payload = dict(PAYLOAD)
    record = make_record(payload)

    repository.create(record)
    payload["budget"] = 999999

    stored = repository.get(
        organization_id=record.request.organization_id,
        approval_id=record.request.approval_id,
    )

    assert stored.payload["budget"] == 5000


def test_get_returns_defensive_copy():
    repository, record = make_repository()

    retrieved = repository.get(
        organization_id=record.request.organization_id,
        approval_id=record.request.approval_id,
    )
    retrieved.payload["budget"] = 999999

    stored = repository.get(
        organization_id=record.request.organization_id,
        approval_id=record.request.approval_id,
    )

    assert stored.payload["budget"] == 5000


def test_list_returns_only_organization_records():
    repository, record = make_repository()

    other_record = make_record()
    other_request = replace(
        other_record.request,
        approval_id="different-approval",
        organization_id="org-002",
    )
    repository.create(
    ApprovalRecord(
        request=other_request,
        payload=other_record.payload,
        decision=other_record.decision,
        decided_by=other_record.decided_by,
        decided_at=other_record.decided_at,
    )
)

    results = repository.list_for_organization(
        organization_id=record.request.organization_id,
    )

    assert len(results) == 1
    assert results[0].request.organization_id == "org-001"


def test_cross_tenant_get_is_rejected():
    repository, record = make_repository()

    with pytest.raises(ApprovalError, match="not found"):
        repository.get(
            organization_id="org-002",
            approval_id=record.request.approval_id,
        )


def test_expired_request_cannot_be_decided():
    repository, record = make_repository()

    with pytest.raises(ApprovalError, match="expired"):
        decide(
            repository,
            record,
            now=NOW + timedelta(hours=2),
        )


def test_payload_hash_mismatch_cannot_be_decided():
    repository, record = make_repository()

    with pytest.raises(ApprovalError, match="payload"):
        repository.decide(
            organization_id=record.request.organization_id,
            approval_id=record.request.approval_id,
            approver_user_id="admin-001",
            decision="approved",
            submitted_payload_hash=calculate_payload_hash({"changed": True}),
            now=NOW,
        )


def test_requester_cannot_decide_own_request():
    repository, record = make_repository()

    with pytest.raises(ApprovalError, match="own"):
        repository.decide(
            organization_id=record.request.organization_id,
            approval_id=record.request.approval_id,
            approver_user_id=record.request.requesting_user_id,
            decision="approved",
            submitted_payload_hash=record.request.payload_hash,
            now=NOW,
        )


def test_decision_is_one_time_only():
    repository, record = make_repository()

    result = decide(repository, record, decision="rejected")

    assert result.decision == "rejected"
    assert result.request.status == "rejected"

    with pytest.raises(ApprovalError, match="no longer pending"):
        decide(repository, record, decision="approved")


def test_concurrent_decisions_allow_only_one_winner():
    repository, record = make_repository()

    def attempt(decision):
        try:
            repository.decide(
                organization_id=record.request.organization_id,
                approval_id=record.request.approval_id,
                approver_user_id=f"admin-{decision}",
                decision=decision,
                submitted_payload_hash=record.request.payload_hash,
                now=NOW,
            )
            return "success"
        except ApprovalError:
            return "rejected"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(attempt, ["approved", "rejected"]))

    assert results.count("success") == 1
    assert results.count("rejected") == 1
