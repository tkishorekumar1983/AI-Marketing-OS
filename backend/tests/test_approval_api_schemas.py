from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.api.v1.approvals import (
    ApprovalCreateRequest,
    ApprovalDecisionRequest,
)


def test_approval_create_request_accepts_valid_input():
    request = ApprovalCreateRequest(
        agent_id="AG001",
        action_type="publish_campaign",
        payload={"campaign_id": "CMP001"},
        expires_at=datetime.now(timezone.utc),
    )
    assert request.agent_id == "AG001"


def test_approval_create_request_rejects_extra_fields():
    with pytest.raises(ValidationError):
        ApprovalCreateRequest(
            agent_id="AG001",
            action_type="publish_campaign",
            payload={},
            expires_at=datetime.now(timezone.utc),
            organization_id="unexpected",
        )


@pytest.mark.parametrize("decision", ["approved", "rejected"])
def test_approval_decision_accepts_valid_decisions(decision):
    request = ApprovalDecisionRequest(
        decision=decision,
        payload={"campaign_id": "CMP001"},
    )
    assert request.decision == decision


def test_approval_decision_rejects_invalid_decision():
    with pytest.raises(ValidationError):
        ApprovalDecisionRequest(
            decision="pending",
            payload={},
        )


def test_approval_decision_rejects_extra_fields():
    with pytest.raises(ValidationError):
        ApprovalDecisionRequest(
            decision="approved",
            payload={},
            user_id="unexpected",
        )
