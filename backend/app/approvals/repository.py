from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from threading import RLock
from typing import Any, Literal, Protocol

from app.approvals.service import (
    ApprovalError,
    ApprovalRequest,
    calculate_payload_hash,
)


ApprovalDecision = Literal["approved", "rejected"]


@dataclass(frozen=True, init=False)
class ApprovalRecord:
    """Approval record with an immutable canonical JSON payload."""

    request: ApprovalRequest
    _payload_json: str
    decision: ApprovalDecision | None
    decided_by: str | None
    decided_at: datetime | None

    def __init__(
        self,
        request: ApprovalRequest,
        payload: dict[str, Any],
        decision: ApprovalDecision | None = None,
        decided_by: str | None = None,
        decided_at: datetime | None = None,
    ) -> None:
        import json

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

        object.__setattr__(self, "request", request)
        object.__setattr__(self, "_payload_json", canonical_payload)
        object.__setattr__(self, "decision", decision)
        object.__setattr__(self, "decided_by", decided_by)
        object.__setattr__(self, "decided_at", decided_at)

    @property
    def payload(self) -> dict[str, Any]:
        import json

        return json.loads(self._payload_json)


class ApprovalRepository(Protocol):
    """Contract for durable approval storage implementations."""

    def create(self, record: ApprovalRecord) -> ApprovalRecord:
        ...

    def get(
        self,
        *,
        organization_id: str,
        approval_id: str,
    ) -> ApprovalRecord:
        ...

    def list_for_organization(
        self,
        *,
        organization_id: str,
    ) -> list[ApprovalRecord]:
        ...

    def decide(
        self,
        *,
        organization_id: str,
        approval_id: str,
        approver_user_id: str,
        decision: ApprovalDecision,
        submitted_payload_hash: str,
        now: datetime | None = None,
    ) -> ApprovalRecord:
        ...


class InMemoryApprovalRepository:
    """
    Thread-safe test implementation.

    This is not durable storage and does not replace PostgreSQL
    transactions, database constraints, or production replay protection.
    """

    def __init__(self) -> None:
        self._records: dict[str, ApprovalRecord] = {}
        self._lock = RLock()

    def create(self, record: ApprovalRecord) -> ApprovalRecord:
        approval_id = record.request.approval_id

        with self._lock:
            if approval_id in self._records:
                raise ApprovalError("Approval request already exists.")

            if record.request.status != "pending":
                raise ApprovalError("New approval requests must be pending.")

            if record.decision is not None:
                raise ApprovalError("New approval requests cannot have a decision.")

            actual_hash = calculate_payload_hash(record.payload)
            if actual_hash != record.request.payload_hash:
                raise ApprovalError(
                    "Approval payload hash does not match the stored payload."
                )

            stored_record = deepcopy(record)
            self._records[approval_id] = stored_record
            return deepcopy(stored_record)

    def get(
        self,
        *,
        organization_id: str,
        approval_id: str,
    ) -> ApprovalRecord:
        with self._lock:
            record = self._records.get(approval_id)

            if record is None or record.request.organization_id != organization_id:
                raise ApprovalError("Approval request not found.")

            return deepcopy(record)

    def list_for_organization(
        self,
        *,
        organization_id: str,
    ) -> list[ApprovalRecord]:
        with self._lock:
            return [
                deepcopy(record)
                for record in self._records.values()
                if record.request.organization_id == organization_id
            ]

    def decide(
        self,
        *,
        organization_id: str,
        approval_id: str,
        approver_user_id: str,
        decision: ApprovalDecision,
        submitted_payload_hash: str,
        now: datetime | None = None,
    ) -> ApprovalRecord:
        current_time = now or datetime.now(timezone.utc)

        if current_time.tzinfo is None:
            raise ApprovalError("Decision timestamp must include a timezone.")

        if decision not in ("approved", "rejected"):
            raise ApprovalError("Invalid approval decision.")

        with self._lock:
            record = self._records.get(approval_id)

            if record is None or record.request.organization_id != organization_id:
                raise ApprovalError("Approval request not found.")

            request = record.request

            if request.status != "pending":
                raise ApprovalError("Approval request is no longer pending.")

            if request.expires_at.tzinfo is None:
                raise ApprovalError("Approval expiry must include a timezone.")

            if request.expires_at <= current_time:
                raise ApprovalError("Approval request has expired.")

            if request.requesting_user_id == approver_user_id:
                raise ApprovalError("Requesters cannot approve their own requests.")

            if request.payload_hash != submitted_payload_hash:
                raise ApprovalError(
                    "Approval payload does not match the requested action."
                )

            updated_request = replace(request, status=decision)

            updated_record = ApprovalRecord(
                request=updated_request,
                payload=record.payload,
                decision=decision,
                decided_by=approver_user_id,
                decided_at=current_time,
            )

            self._records[approval_id] = updated_record
            return deepcopy(updated_record)


