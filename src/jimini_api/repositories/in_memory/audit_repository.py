from __future__ import annotations

from jimini_api.models.audit_event import AuditEvent


class InMemoryAuditRepository:
    def __init__(self) -> None:
        self._items: list[AuditEvent] = []

    def append(self, event: AuditEvent) -> AuditEvent:
        self._items.append(event)
        return event

    def snapshot(self) -> list[AuditEvent]:
        return list(self._items)

    def restore(self, snapshot: list[AuditEvent]) -> None:
        self._items = snapshot
