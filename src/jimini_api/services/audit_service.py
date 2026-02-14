from __future__ import annotations

from datetime import datetime
from uuid import UUID

from jimini_api.models.audit_event import AuditEvent
from jimini_api.repositories.interfaces import AuditRepository


class AuditService:
    def __init__(self, audit_repo: AuditRepository) -> None:
        self._audit_repo = audit_repo

    def list_audit_events(
        self,
        *,
        actor_id: UUID,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        encounter_id: UUID | None = None,
    ) -> list[AuditEvent]:
        _ = actor_id
        return self._audit_repo.list_filtered(
            start_date=start_date,
            end_date=end_date,
            encounter_id=encounter_id,
        )
