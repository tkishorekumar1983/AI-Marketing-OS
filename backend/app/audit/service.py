import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


class AuditEventError(Exception):
    """Raised when an audit event contains invalid data."""


@dataclass(frozen=True)
class AuditEvent:
    event_id: str
    actor_user_id: str
    organization_id: str
    action: str
    target_user_id: str | None
    details: dict[str, Any]
    occurred_at: datetime

    def to_admin_audit_log(self) -> dict[str, Any]:
        """Map the event to the existing admin_audit_logs columns."""
        return {
            "actor_user_id": self.actor_user_id,
            "organization_id": self.organization_id,
            "action": self.action,
            "target_user_id": self.target_user_id,
            "details": {
                **self.details,
                "event_id": self.event_id,
                "occurred_at": self.occurred_at.isoformat(),
            },
        }


def create_audit_event(
    *,
    actor_user_id: str,
    organization_id: str,
    action: str,
    details: dict[str, Any],
    target_user_id: str | None = None,
    now: datetime | None = None,
) -> AuditEvent:
    """Build a validated, immutable audit event without database writes."""

    for field_name, value in (
        ("actor_user_id", actor_user_id),
        ("organization_id", organization_id),
        ("action", action),
    ):
        if not isinstance(value, str) or not value.strip():
            raise AuditEventError(f"{field_name} is required.")

    if not re.fullmatch(
        r"[a-z][a-z0-9_]{1,63}\.[a-z][a-z0-9_]{1,63}",
        action,
    ):
        raise AuditEventError("Action must use a valid category.event format.")

    if target_user_id is not None and (
        not isinstance(target_user_id, str) or not target_user_id.strip()
    ):
        raise AuditEventError("target_user_id must be a non-empty string.")

    if not isinstance(details, dict):
        raise AuditEventError("Audit details must be an object.")

    try:
        import json
        safe_details = json.loads(json.dumps(
            details,
            allow_nan=False,
            ensure_ascii=False,
        ))
    except (TypeError, ValueError) as exc:
        raise AuditEventError("Audit details must contain valid JSON data.") from exc

    occurred_at = now or datetime.now(timezone.utc)

    if occurred_at.tzinfo is None:
        raise AuditEventError("Audit timestamp must include a timezone.")

    return AuditEvent(
        event_id=str(uuid4()),
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        action=action,
        target_user_id=target_user_id,
        details=safe_details,
        occurred_at=occurred_at,
    )
