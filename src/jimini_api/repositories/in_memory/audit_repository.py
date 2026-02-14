from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from jimini_api.models.audit_event import AuditEvent


class InMemoryAuditRepository:
    def __init__(self) -> None:
        self._items: list[AuditEvent] = []

    def append(self, event: AuditEvent) -> AuditEvent:
        self._items.append(event)
        return event

    def list_filtered(
        self,
        *,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        encounter_id: UUID | None = None,
    ) -> list[AuditEvent]:
        filtered: list[AuditEvent] = []
        encounter_id_str = str(encounter_id) if encounter_id is not None else None

        for event in self._items:
            # Defensive guard: enforce non-null/non-empty resource_id invariant.
            if not event.resource_id:
                continue

            timestamp = event.timestamp.astimezone(UTC)

            if start_date is not None and timestamp < start_date.astimezone(UTC):
                continue
            if end_date is not None and timestamp > end_date.astimezone(UTC):
                continue
            if encounter_id_str is not None and event.resource_id != encounter_id_str:
                continue

            filtered.append(event)

        return sorted(filtered, key=lambda item: (item.timestamp, str(item.audit_id)))

    def snapshot(self) -> list[AuditEvent]:
        return list(self._items)

    def restore(self, snapshot: list[AuditEvent]) -> None:
        self._items = snapshot
